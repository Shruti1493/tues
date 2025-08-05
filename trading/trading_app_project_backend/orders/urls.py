# trading_app_project_backend/orders/urls.py
from django.urls import path
from .views import BuyOrderView, SellOrderView, TransactionHistoryView

urlpatterns = [
    path('buy/', BuyOrderView.as_view(), name='buy_order'),
    path('sell/', SellOrderView.as_view(), name='sell_order'),
    path('history/', TransactionHistoryView.as_view(), name='transaction_history'),
]