from django.urls import path
from . import views

app_name = "transactions"
urlpatterns = [
    path("", views.transaction_list, name="list"),
    path("add/", views.transaction_form, name="add"),
    path("<int:pk>/edit/", views.transaction_form, name="edit"),
    path("<int:pk>/delete/", views.transaction_delete, name="delete"),
    path("import/", views.csv_import, name="import"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("categorization/", views.categorization, name="categorization"),
    path("suggest/", views.suggest, name="suggest"),
]
