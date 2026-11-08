from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = "app"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("signup/", views.signup_view, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="app/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("skills/", views.skill_list_view, name="skill_list"),
    path("my-offers/", views.my_offers_view, name="my_offers"),
    path("my-offers/<int:offer_id>/delete/", views.delete_offer_view, name="delete_offer"),
    path("my-wants/", views.my_wants_view, name="my_wants"),
    path("my-wants/<int:want_id>/delete/", views.delete_want_view, name="delete_want"),
    path("send-request/", views.send_trade_request_view, name="send_trade_request"),
    path("my-requests/", views.my_trade_requests_view, name="my_trade_requests"),
    path("requests/<int:request_id>/accept/", views.accept_trade_request_view, name="accept_trade_request"),
    path("requests/<int:request_id>/reject/", views.reject_trade_request_view, name="reject_trade_request"),
    path("requests/<int:request_id>/cancel/", views.cancel_trade_request_view, name="cancel_trade_request"),
    path("matches/", views.find_matches_view, name="find_matches"),
    path("find-circles/", views.find_circles_view, name="find_circles"),
    path("trades/", views.my_trades_view, name="my_trades"),
    path("trades/<int:trade_id>/complete/", views.complete_trade_view, name="complete_trade"),
    path("skills/add/", views.add_skill_view, name="add_skill"),
    path("trades/<int:trade_id>/review/", views.leave_review_view, name="leave_review"),
    path("reviews/", views.my_reviews_view, name="my_reviews"),
    path('notifications/', views.notifications_view, name='notifications'),
    path("trades/<int:trade_id>/messages/", views.trade_messages_view, name="trade_messages"),
    path("circles/start/", views.start_or_accept_circle_view, name="start_circle"),
    path("circles/proposals/", views.circle_proposals_view, name="circle_proposals"),
]