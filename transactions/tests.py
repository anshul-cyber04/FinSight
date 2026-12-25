from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from django.urls import reverse
from rest_framework.test import APIClient
from .categorizer import dataset, evaluate
from .models import Transaction

User = get_user_model()
PAYLOAD = {"date": "2026-11-01", "merchant": "Amber Spoon", "description": "lunch meal", "amount": "125.50", "kind": "expense", "category": "food"}

class TransactionTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice")
        self.bob = User.objects.create_user(username="bob")
        self.other = Transaction.objects.create(user=self.bob, **{**PAYLOAD, "merchant": "Private merchant"})
        self.client.force_login(self.alice)

    def test_anonymous_redirect(self):
        self.client.logout()
        for name in ["list", "add", "dashboard", "import", "categorization", "suggest"]:
            self.assertEqual(self.client.get(reverse(f"transactions:{name}")).status_code, 302)

    def test_create_and_decimal(self):
        self.assertRedirects(self.client.post(reverse("transactions:add"), {**PAYLOAD, "user": self.bob.pk}), reverse("transactions:list"))
        item = Transaction.objects.get(user=self.alice)
        self.assertEqual(item.amount, Decimal("125.50"))

    def test_invalid_amount(self):
        for amount in ["-1", "0", "1.001", "12345678901.00"]:
            self.assertEqual(self.client.post(reverse("transactions:add"), {**PAYLOAD, "amount": amount}).status_code, 200)
        self.assertFalse(Transaction.objects.filter(user=self.alice).exists())

    def test_list_private(self):
        self.assertNotContains(self.client.get(reverse("transactions:list")), "Private merchant")

    def test_edit_delete_private(self):
        for name in ["edit", "delete"]:
            url = reverse(f"transactions:{name}", args=[self.other.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, PAYLOAD).status_code, 404)
        self.assertTrue(Transaction.objects.filter(pk=self.other.pk).exists())

    def test_own_edit_delete(self):
        item = Transaction.objects.create(user=self.alice, **PAYLOAD)
        self.assertRedirects(self.client.post(reverse("transactions:edit", args=[item.pk]), {**PAYLOAD, "category": "other"}), reverse("transactions:list"))
        item.refresh_from_db()
        self.assertEqual(item.category, "other")
        url = reverse("transactions:delete", args=[item.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(Transaction.objects.filter(pk=item.pk).exists())
        self.assertRedirects(self.client.post(url), reverse("transactions:list"))
        self.assertFalse(Transaction.objects.filter(pk=item.pk).exists())

    def test_dashboard_is_private_and_exact(self):
        Transaction.objects.create(user=self.alice, **{**PAYLOAD, "amount": "0.10"})
        Transaction.objects.create(user=self.alice, **{**PAYLOAD, "amount": "0.20"})
        res = self.client.get(reverse("transactions:dashboard"))
        self.assertEqual(res.context["expense"], Decimal("0.30"))
        self.assertEqual(res.context["balance"], Decimal("-0.30"))
        self.assertEqual(res.context["monthly"][0]["expense"], Decimal("0.30"))

    def test_csrf_required(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.alice)
        self.assertEqual(csrf_client.post(reverse("transactions:add"), PAYLOAD).status_code, 403)

    def test_suggestion(self):
        res = self.client.get(reverse("transactions:suggest"), {"merchant": "Amber Spoon", "description": "lunch meal"})
        self.assertEqual(res.json()["keyword"], "food")
        self.assertIn(res.json()["ml"], Transaction.Category.values)

    def test_categorization_page(self):
        self.assertContains(self.client.get(reverse("transactions:categorization")), "Synthetic examples only")

class CSVTests(TestCase):
    header = "date,merchant,description,amount,kind,category\n"
    row = "2026-11-01,Amber Spoon,lunch meal,125.50,expense,food\n"

    def setUp(self):
        self.user = User.objects.create_user(username="alice")
        self.other = User.objects.create_user(username="bob")
        self.client.force_login(self.user)
        self.url = reverse("transactions:import")

    def upload(self, text):
        return self.client.post(self.url, {"action": "preview", "file": SimpleUploadedFile("sample.csv", text.encode(), content_type="text/csv")})

    def test_preview_duplicate_and_confirm(self):
        Transaction.objects.create(user=self.other, **PAYLOAD)
        response = self.upload(self.header + self.row + self.row)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Transaction.objects.filter(user=self.user).exists())
        token = response.context["token"]
        self.assertTrue(token)
        self.assertFalse(response.context["rows"][0]["duplicate"])
        self.assertTrue(response.context["rows"][1]["duplicate"])
        self.assertRedirects(self.client.post(self.url, {"action": "confirm", "token": token}), reverse("transactions:list"))
        self.assertEqual(Transaction.objects.filter(user=self.user).count(), 1)
        self.client.post(self.url, {"action": "confirm", "token": token})
        self.assertEqual(Transaction.objects.filter(user=self.user).count(), 1)
        self.assertTrue(self.upload(self.header + self.row).context["rows"][0]["duplicate"])

    def test_invalid_csv_blocks_confirmation(self):
        response = self.upload(self.header + self.row + "2026-11-02,Test,invalid,-2,expense,food\n")
        self.assertTrue(response.context["errors"])
        self.assertFalse(response.context["token"])
        self.assertFalse(Transaction.objects.exists())

    def test_bad_header(self):
        self.assertTrue(self.upload("wrong,headers\n1,2\n").context["errors"])

    def test_wrong_token(self):
        self.upload(self.header + self.row)
        self.client.post(self.url, {"action": "confirm", "token": "wrong"})
        self.assertFalse(Transaction.objects.exists())

class APITests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice")
        self.bob = User.objects.create_user(username="bob")
        self.other = Transaction.objects.create(user=self.bob, **PAYLOAD)
        self.api = APIClient()
        self.url = reverse("transaction-list")

    def test_auth_required(self):
        self.assertEqual(self.api.get(self.url).status_code, 403)

    def test_private_list_and_detail(self):
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.get(self.url).json()["count"], 0)
        url = reverse("transaction-detail", args=[self.other.pk])
        self.assertEqual(self.api.get(url).status_code, 404)
        self.assertEqual(self.api.patch(url, {"amount": "1.00"}).status_code, 404)
        self.assertEqual(self.api.delete(url).status_code, 404)

    def test_create_edit_delete(self):
        self.api.force_authenticate(self.alice)
        res = self.api.post(self.url, {**PAYLOAD, "user": self.bob.pk}, format="json")
        self.assertEqual(res.status_code, 201)
        item = Transaction.objects.get(pk=res.json()["id"])
        self.assertEqual(item.user, self.alice)
        url = reverse("transaction-detail", args=[item.pk])
        self.assertEqual(self.api.patch(url, {"category": "other"}, format="json").status_code, 200)
        self.assertEqual(self.api.delete(url).status_code, 204)

    def test_amount_validation(self):
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.post(self.url, {**PAYLOAD, "amount": "-1"}, format="json").status_code, 400)

    def test_session_api_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.alice)
        self.assertEqual(client.post(self.url, PAYLOAD, format="json").status_code, 403)

class ModelEvaluationTests(TestCase):
    def test_merchant_disjoint_and_comparison(self):
        train, test = dataset()
        self.assertFalse({m for m, _, _ in train} & {m for m, _, _ in test})
        result = evaluate()
        self.assertEqual(result["test_rows"], len(test))
        self.assertEqual(len(result["scores"]), 2)
        for score in result["scores"]:
            self.assertTrue(0 <= score["accuracy"] <= 1)
            self.assertTrue(0 <= score["macro_f1"] <= 1)
