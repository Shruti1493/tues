# trading_app_project_backend/market/views.py
import os
import csv
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from django.conf import settings

# Keep other imports and views as they were, or add them here if this is a fresh file

class FetchTickerDataByTimestampView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, ticker):
        """
        Fetches specific minute-by-minute stock data for a given ticker and timestamp
        from local CSV files located in market/livedata/.

        Expected URL: /market/data/<ticker>/?timestamp=YYYY-MM-DD HH:MM:SS
        Example: /market/data/AAPL/?timestamp=2025-06-30%2009:30:00
        """
        requested_timestamp_str = request.query_params.get('timestamp')
        
        if not requested_timestamp_str:
            return Response(
                {"error": "Timestamp parameter is required. Format: YYYY-MM-DD HH:MM:SS"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # --- MODIFICATION START ---
        # Construct the file path for CSV in the new 'livedata' directory
        live_data_dir = os.path.join(settings.BASE_DIR, 'market', 'livedata')
        # Use ticker.lower() to match the filename convention 'simulated_{tickername}_live.csv'
        file_path = os.path.join(live_data_dir, f"simulated_{ticker.lower()}_live.csv") 
        # --- MODIFICATION END ---

        if not os.path.exists(file_path):
            return Response(
                {"error": f"Data file for ticker '{ticker}' not found at {file_path}. Please check the ticker name and file existence."},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            found_data = None
            with open(file_path, 'r', newline='') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    if row.get('timestamp') == requested_timestamp_str:
                        found_data = row
                        break

            if found_data:
                try:
                    # Convert numeric fields from string to float/int
                    found_data['ticker'] = ticker
                    found_data['open'] = float(found_data['open'])
                    found_data['high'] = float(found_data['high'])
                    found_data['low'] = float(found_data['low'])
                    found_data['close'] = float(found_data['close'])
                    found_data['volume'] = int(found_data['volume'])
                except ValueError as ve:
                    return Response(
                        {"error": f"Data conversion error in CSV for {ticker}: {str(ve)}. Check numeric formats."},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )
                return Response(found_data, status=status.HTTP_200_OK)
            else:
                return Response(
                    {"message": f"No data found for {ticker} at timestamp {requested_timestamp_str} in {file_path}"},
                    status=status.HTTP_404_NOT_FOUND
                )

        except Exception as e:
            return Response(
                {"error": f"An unexpected error occurred while reading CSV for {ticker}: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            

class FetchAllTickersCurrentDataView(APIView):
    permission_classes = [AllowAny]

    # Define the specific list of tickers to display
    TARGET_TICKERS = ["AAPL", "GOOG", "MSFT", "TSLA", "UL", "WMT", "IBM"]

    def get(self, request):
        """
        Displays a comprehensive list of all specified tradable stocks with their current prices.
        Current price is derived from the latest available minute's data in their respective CSV files.
        """
        live_data_dir = os.path.join(settings.BASE_DIR, 'market', 'livedata')
        all_tickers_data = []

        for ticker in self.TARGET_TICKERS:
            file_path = os.path.join(live_data_dir, f"simulated_{ticker.lower()}_live.csv")

            if not os.path.exists(file_path):
                # If a file is missing for a target ticker, skip it or log a warning
                print(f"Warning: Data file for {ticker} not found at {file_path}. Skipping.")
                continue

            try:
                # Read all data for the ticker to find daily OHLCV and latest LTP
                daily_data = []
                with open(file_path, 'r', newline='') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        try:
                            # Convert numeric fields to float/int immediately
                            row['open'] = float(row['open'])
                            row['high'] = float(row['high'])
                            row['low'] = float(row['low'])
                            row['close'] = float(row['close'])
                            row['volume'] = int(row['volume'])
                            daily_data.append(row)
                        except ValueError as ve:
                            print(f"Warning: Data conversion error in {ticker} CSV row {row.get('timestamp')}: {ve}. Skipping row.")
                            continue # Skip this row if conversion fails

                if not daily_data:
                    print(f"Warning: No valid data found in {ticker} CSV. Skipping.")
                    continue

                # Calculate daily summary metrics
                first_entry = daily_data[0]
                last_entry = daily_data[-1]

                daily_open = first_entry['open']
                daily_high = max(row['high'] for row in daily_data)
                daily_low = min(row['low'] for row in daily_data)
                daily_ltp = last_entry['close'] # Last Traded Price is the last close
                daily_volume = sum(row['volume'] for row in daily_data)
                daily_change = daily_ltp - daily_open

                all_tickers_data.append({
                    'ticker': ticker,
                    'LTP': daily_ltp,
                    'high': daily_high,
                    'low': daily_low,
                    'open': daily_open,
                    'change': daily_change,
                    'volume': daily_volume,
                    'timestamp': last_entry['timestamp'] # Timestamp of the latest data point
                })

            except Exception as e:
                print(f"Error processing CSV for {ticker}: {e}. Skipping.")
                # Optionally, return an error response for this specific ticker or log it
                continue
        
        # Sort the final list by ticker name for consistent display
        all_tickers_data.sort(key=lambda x: x['ticker'])

        return Response(all_tickers_data, status=status.HTTP_200_OK)

