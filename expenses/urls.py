from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add/', views.add_expense, name='add_expense'),
    path('edit/<int:pk>/', views.edit_expense, name='edit_expense'),
    path('delete/<int:pk>/', views.delete_expense, name='delete_expense'),
    path('history/', views.expense_history, name='expense_history'),
    path('borrow/', views.add_borrow, name='add_borrow'),
    path('settle/', views.settle_up, name='settle_up'),
    path('roommates/', views.manage_roommates, name='manage_roommates'),
    path('roommates/delete/<int:pk>/', views.delete_roommate, name='delete_roommate'),
    path('monthly/', views.monthly_summary, name='monthly_summary'),
    path('export/pdf/', views.export_pdf, name='export_pdf'),
]
