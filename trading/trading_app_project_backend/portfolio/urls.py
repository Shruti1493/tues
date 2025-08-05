# transactions_app/urls.py
from django.urls import path
from .views import *

urlpatterns = [
    path('store_transaction/', TransactionAPIView.as_view(), name='store_transaction'),
    path('portfolio/<str:user_id>/', PortfolioAPIView.as_view(), name='user_portfolio'),
]

