# trading_app_project_backend/market/urls.py
from django.urls import path
from .views import (
    # Only import the view you are using in this specific urls.py snippet
    FetchTickerDataByTimestampView,
    FetchAllTickersCurrentDataView
    # If you have other views like FetchTickersView, FetchTickerDetailView etc.,
    # they should be imported here and have their own paths defined.
    # For this specific request, I'm assuming you only want the timestamp-based fetch.
    # If you want the previous FetchTickersView (which returns all tickers),
    # you'd need to re-add its view class and path.
)

urlpatterns = [
    # Corrected path for FetchTickerDataByTimestampView
    # It now correctly expects a 'ticker' in the URL path
    path('data/<str:ticker>/', FetchTickerDataByTimestampView.as_view(), name='fetch_ticker_data_by_timestamp'),
    

    # If you still want a /market/fetchTickers/ endpoint that returns a list of all tickers,
    # you would need a separate view for that (e.g., FetchTickersListView)
    # and its corresponding path here. The FetchTickerDataByTimestampView is not designed for that.
    # Example (if you had a FetchTickersListView):
    path('fetchTickers/', FetchAllTickersCurrentDataView.as_view(), name='fetch_tickers_list'),
]