from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum, F
from django.db.models.functions import Coalesce
from datetime import timedelta
from django.utils import timezone
from decimal import Decimal

from .models import Transaction
from .serializers import TransactionSerializer, UserPortfolioSerializer


class TransactionAPIView(APIView):
    """
    API View to handle incoming transaction data.
    Accepts POST requests to store transaction records.
    """
    def post(self, request, *args, **kwargs):
        """
        Handles POST requests to create a new transaction record.
        """
        serializer = TransactionSerializer(data=request.data)
        if serializer.is_valid():
            try:
                serializer.save()
                return Response(
                    {"message": "Transaction stored successfully", "data": serializer.data},
                    status=status.HTTP_201_CREATED
                )
            except Exception as e:
                # Catch any unexpected errors during save
                return Response(
                    {"error": f"An unexpected error occurred: {str(e)}"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        else:
            # Return validation errors if data is invalid
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




class PortfolioAPIView(APIView):
    """
    API View to retrieve a user's stock portfolio data.
    Calculates current holdings, average cost, and short/long term shares.
    """
    def get(self, request, user_id, *args, **kwargs):
        # Fetch all transactions for the given user, ordered by timestamp
        transactions = Transaction.objects.filter(user_id=user_id).order_by('transaction_timestamp')

        if not transactions.exists():
            return Response(
                {"user_id": user_id, "portfolio": [], "message": "No transactions found for this user."},
                status=status.HTTP_200_OK # Or 404 if you prefer
            )

        # Dictionary to hold portfolio data per stock
        # { 'STOCK_SYMBOL': { 'current_shares': N, 'total_cost': C, 'purchase_lots': [] } }
        portfolio_data = {}

        # Define short-term holding period (e.g., 1 year)
        SHORT_TERM_THRESHOLD = timedelta(days=365)
        now = timezone.now()

        for transaction in transactions:
            stock = transaction.stock
            num_shares = transaction.num_shares
            total_amount = transaction.total_amount
            transaction_type = transaction.transaction_type.upper()
            timestamp = transaction.transaction_timestamp

            if stock not in portfolio_data:
                portfolio_data[stock] = {
                    'current_shares': Decimal('0.0'),
                    'total_cost': Decimal('0.0'),
                    'purchase_lots': [] # Stores (shares, cost_per_share, purchase_date)
                }

            if transaction_type == 'BUY':
                portfolio_data[stock]['current_shares'] += num_shares
                portfolio_data[stock]['total_cost'] += total_amount
                # Add to purchase lots for FIFO-like short/long term tracking
                cost_per_share = total_amount / num_shares if num_shares > 0 else Decimal('0.0')
                portfolio_data[stock]['purchase_lots'].append({
                    'shares': num_shares,
                    'cost_per_share': cost_per_share,
                    'purchase_date': timestamp
                })
                # Sort purchase lots by date to ensure FIFO
                portfolio_data[stock]['purchase_lots'].sort(key=lambda x: x['purchase_date'])

            elif transaction_type == 'SELL':
                shares_to_sell = num_shares
                portfolio_data[stock]['current_shares'] -= shares_to_sell

                # Adjust total_cost proportionally based on average cost of remaining shares
                # This is a simplified approach for average cost basis after selling
                if portfolio_data[stock]['current_shares'] < 0:
                    # This implies selling more shares than owned, which shouldn't happen
                    # in a valid system, but we handle it by setting to zero.
                    portfolio_data[stock]['current_shares'] = Decimal('0.0')
                    portfolio_data[stock]['total_cost'] = Decimal('0.0')
                elif portfolio_data[stock]['current_shares'] == 0:
                    portfolio_data[stock]['total_cost'] = Decimal('0.0')
                else:
                    # Calculate new total cost based on remaining shares and original average cost
                    # This is an approximation for average cost basis
                    if portfolio_data[stock]['total_cost'] > 0:
                        avg_cost_before_sell = portfolio_data[stock]['total_cost'] / (portfolio_data[stock]['current_shares'] + shares_to_sell)
                        portfolio_data[stock]['total_cost'] = portfolio_data[stock]['current_shares'] * avg_cost_before_sell
                    else:
                        portfolio_data[stock]['total_cost'] = Decimal('0.0')


                # FIFO logic for short/long term shares
                # This is a more accurate way to track short/long term shares by consuming lots
                remaining_shares_to_sell = shares_to_sell
                new_purchase_lots = []
                for lot in portfolio_data[stock]['purchase_lots']:
                    if remaining_shares_to_sell <= 0:
                        new_purchase_lots.append(lot)
                        continue

                    if lot['shares'] <= remaining_shares_to_sell:
                        # Consume the entire lot
                        remaining_shares_to_sell -= lot['shares']
                    else:
                        # Consume part of the lot
                        lot['shares'] -= remaining_shares_to_sell
                        remaining_shares_to_sell = 0
                        new_purchase_lots.append(lot)
                portfolio_data[stock]['purchase_lots'] = new_purchase_lots


        # Finalize portfolio data for serialization
        final_portfolio = []
        for stock_symbol, data in portfolio_data.items():
            current_shares = data['current_shares']
            total_cost = data['total_cost']

            # Calculate average cost (handle division by zero if no shares)
            average_cost = total_cost / current_shares if current_shares > 0 else Decimal('0.0')

            short_term_shares = Decimal('0.0')
            long_term_shares = Decimal('0.0')

            # Categorize remaining shares based on purchase lots
            for lot in data['purchase_lots']:
                if now - lot['purchase_date'] < SHORT_TERM_THRESHOLD:
                    short_term_shares += lot['shares']
                else:
                    long_term_shares += lot['shares']

            # Ensure total short_term_shares + long_term_shares equals current_shares
            # Due to floating point or complex sell logic, there might be slight discrepancies.
            # This ensures consistency for the output.
            total_categorized_shares = short_term_shares + long_term_shares
            if total_categorized_shares != current_shares:
                # Distribute any difference to long-term for simplicity, or refine logic
                diff = current_shares - total_categorized_shares
                if diff > 0:
                    long_term_shares += diff
                elif diff < 0:
                    # This case implies an error in lot tracking or selling more than owned
                    # For robust systems, this would trigger an alert/error.
                    # Here, we'll just ensure it doesn't go negative.
                    if long_term_shares + diff >= 0:
                        long_term_shares += diff
                    else:
                        short_term_shares += long_term_shares + diff # Reduce short term if long term goes negative
                        long_term_shares = Decimal('0.0')


            if current_shares > 0: # Only include stocks currently held
                final_portfolio.append({
                    'stock': stock_symbol,
                    'current_shares': int(current_shares), # Convert to int as num_shares is int
                    'average_cost': average_cost.quantize(Decimal('0.0001')), # Quantize for consistent decimal places
                    'short_term_shares': int(short_term_shares),
                    'long_term_shares': int(long_term_shares)
                })

        # Sort the final portfolio by stock symbol for consistent output
        final_portfolio.sort(key=lambda x: x['stock'])

        response_data = {
            "user_id": user_id,
            "portfolio": final_portfolio
        }

        serializer = UserPortfolioSerializer(response_data)
        return Response(serializer.data, status=status.HTTP_200_OK)
