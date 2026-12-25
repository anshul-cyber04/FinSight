from collections import defaultdict
from decimal import Decimal
from secrets import token_urlsafe
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction as db_transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_GET
from .categorizer import evaluate, keyword, predict
from .csv_import import existing_keys, key, parse_csv
from .forms import CSVForm, TransactionForm
from .models import Transaction

def owned(request):
    return Transaction.objects.filter(user=request.user)

@login_required
def transaction_list(request):
    qs = owned(request)
    kind = request.GET.get("kind", "")
    if kind in Transaction.Kind.values:
        qs = qs.filter(kind=kind)
    query = request.GET.get("q", "").strip()[:120]
    if query:
        from django.db.models import Q
        qs = qs.filter(Q(merchant__icontains=query) | Q(description__icontains=query))
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "transactions/list.html", {"page": page, "kind": kind, "q": query})

@login_required
def transaction_form(request, pk=None):
    item = get_object_or_404(owned(request), pk=pk) if pk is not None else None
    form = TransactionForm(request.POST if request.method == "POST" else None, instance=item)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.save()
        messages.success(request, "Transaction saved.")
        return redirect("transactions:list")
    return render(request, "transactions/form.html", {"form": form, "item": item})

@login_required
def transaction_delete(request, pk):
    item = get_object_or_404(owned(request), pk=pk)
    if request.method == "POST":
        item.delete()
        messages.success(request, "Transaction deleted.")
        return redirect("transactions:list")
    return render(request, "transactions/delete.html", {"item": item})

@login_required
def csv_import(request):
    form = CSVForm(request.POST or None, request.FILES or None)
    rows, errors, token = [], [], ""
    if request.method == "POST" and request.POST.get("action") == "confirm":
        preview = request.session.get("csv_preview", {})
        if (not preview or preview.get("user") != str(request.user.pk)
                or preview.get("token") != request.POST.get("token")):
            messages.error(request, "Preview expired. Upload your CSV again.")
            return redirect("transactions:import")
        with db_transaction.atomic():
            seen = existing_keys(request.user)
            inserted = skipped = 0
            for entry in preview["rows"]:
                validated = TransactionForm(entry["data"])
                if not validated.is_valid():
                    raise ValueError("Stored preview failed validation.")
                fingerprint = key(validated.cleaned_data)
                if entry["duplicate"] or fingerprint in seen:
                    skipped += 1
                    continue
                item = validated.save(commit=False)
                item.user = request.user
                item.save()
                seen.add(fingerprint)
                inserted += 1
        request.session.pop("csv_preview", None)
        messages.success(request, f"Imported {inserted} transactions; skipped {skipped} duplicates.")
        return redirect("transactions:list")
    if request.method == "POST":
        request.session.pop("csv_preview", None)
        if form.is_valid():
            rows, errors = parse_csv(form.cleaned_data["file"], request.user)
            if rows and not errors:
                token = token_urlsafe(24)
                request.session["csv_preview"] = {"user": str(request.user.pk), "token": token, "rows": rows}
    return render(request, "transactions/import.html", {"form": form, "rows": rows, "errors": errors, "token": token})

@login_required
def dashboard(request):
    months = defaultdict(lambda: {"income": Decimal("0"), "expense": Decimal("0")})
    categories = defaultdict(lambda: Decimal("0"))
    income = expense = Decimal("0")
    for item in owned(request).iterator():
        months[item.date.strftime("%Y-%m")][item.kind] += item.amount
        if item.kind == Transaction.Kind.INCOME:
            income += item.amount
        else:
            expense += item.amount
            categories[item.get_category_display()] += item.amount
    maximum = max((max(v.values()) for v in months.values()), default=Decimal("1")) or Decimal("1")
    monthly = [{"month": month, **values,
                "income_width": round(values["income"] / maximum * 100, 2),
                "expense_width": round(values["expense"] / maximum * 100, 2)}
               for month, values in sorted(months.items())[-12:]]
    breakdown = [{"label": label, "amount": amount, "width": round(amount / expense * 100, 2)}
                 for label, amount in sorted(categories.items(), key=lambda pair: -pair[1])] if expense else []
    return render(request, "transactions/dashboard.html", {
        "income": income, "expense": expense, "balance": income-expense,
        "monthly": monthly, "breakdown": breakdown,
    })

@login_required
def categorization(request):
    return render(request, "transactions/categorization.html", {"report": evaluate()})

@login_required
@require_GET
def suggest(request):
    merchant = request.GET.get("merchant", "").strip()[:120]
    description = request.GET.get("description", "").strip()[:200]
    if not merchant:
        return JsonResponse({"error": "Enter a merchant first."}, status=400)
    return JsonResponse({"keyword": keyword(merchant, description), "ml": predict(merchant, description)})
