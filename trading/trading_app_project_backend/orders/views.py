# trading_app_project_backend/orders/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db import transaction # Import for Django database transactions
from django.shortcuts import get_object_or_404 # Helper for retrieving objects
from .serializers import OrderSerializer, TransactionSerializer
from .models import Transaction # Import the Transaction model

from account.models import User # Import your custom User model
from datetime import datetime # For timestamps

class BaseOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def process_order(self, request, order_type):
        serializer = OrderSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        ticker = serializer.validated_data['ticker'].upper() # Ensure ticker is uppercase
        price = serializer.validated_data['price']
        num_shares = serializer.validated_data['num_shares']
        
        user = request.user # The authenticated user object
        total_amount = price * num_shares

        try:
            # Get the Stock object from SQLite
            

            # Use Django's atomic transaction for consistency across multiple model saves
            with transaction.atomic():
                # 1. Update User's Virtual Balance
                user.refresh_from_db() # Get the latest balance from DB to avoid race conditions
                current_balance = user.virtual_balance

                # 2. Get or create Portfolio Holding
                portfolio_holding, created = PortfolioHolding.objects.get_or_create(
                    user=user,
                    stock=stock,
                    defaults={'shares_owned': 0, 'average_cost': 0.0000, 'total_invested': 0.0000}
                )
                
                current_shares = portfolio_holding.shares_owned
                current_total_invested = portfolio_holding.total_invested

                if order_type == 'BUY':
                    if current_balance < total_amount:
                        raise ValueError("Insufficient virtual balance.")
                    
                    user.virtual_balance -= total_amount
                    
                    new_shares = current_shares + num_shares
                    new_total_invested = current_total_invested + total_amount
                    new_average_cost = new_total_invested / new_shares if new_shares > 0 else 0.0

                    portfolio_holding.shares_owned = new_shares
                    portfolio_holding.average_cost = new_average_cost
                    portfolio_holding.total_invested = new_total_invested

                elif order_type == 'SELL':
                    if current_shares < num_shares:
                        raise ValueError("Insufficient shares to sell.")
                    
                    user.virtual_balance += total_amount
                    
                    new_shares = current_shares - num_shares
                    
                    if new_shares == 0:
                        new_average_cost = 0.0000
                        new_total_invested = 0.0000
                    else:
                        # Proportionally reduce total_invested based on sold shares
                        new_total_invested = current_total_invested * (new_shares / current_shares) 
                        new_average_cost = new_total_invested / new_shares

                    portfolio_holding.shares_owned = new_shares
                    portfolio_holding.average_cost = new_average_cost
                    portfolio_holding.total_invested = new_total_invested
                
                # Save changes to user and portfolio holding within the transaction
                user.save()
                if portfolio_holding.shares_owned == 0 and not created:
                    portfolio_holding.delete() # Delete holding if shares become zero
                else:
                    portfolio_holding.save()

                # 3. Record the Transaction
                transaction_obj = Transaction.objects.create(
                    user=user,
                    stock=stock,
                    transaction_type=order_type,
                    price_per_share=price,
                    num_shares=num_shares,
                    total_amount=total_amount,
                    status='COMPLETED' # Assuming immediate completion
                )
                
                return Response({'status': 'success', 'txnID': transaction_obj.transaction_id}, status=status.HTTP_200_OK)

        except ValueError as ve:
            return Response({'status': 'failure', 'message': str(ve)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'status': 'failure', 'message': f"An unexpected error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BuyOrderView(BaseOrderView):
    def post(self, request):
        return self.process_order(request, 'BUY')

class SellOrderView(BaseOrderView):
    def post(self, request):
        return self.process_order(request, 'SELL')

class TransactionHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        transactions_queryset = Transaction.objects.filter(user=user).select_related('stock').order_by('-transaction_timestamp')
        
        serializer = TransactionSerializer(transactions_queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)