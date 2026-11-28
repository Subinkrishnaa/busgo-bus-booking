from django.urls import path
from BUSGO import views

urlpatterns = [
    path('', views.index, name='index'),
    path('search', views.search, name='search'),
    path('trip/<int:trip_id>/book', views.book, name='book'),
    path('ticket/<str:reference>', views.ticket, name='ticket'),
    path('ticket/<str:reference>/cancel', views.cancel, name='cancel'),
    path('track', views.track, name='track'),
]