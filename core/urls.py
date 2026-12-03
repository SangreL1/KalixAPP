from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.today_view, name='today'),
    path('registro/', views.register_view, name='register'),
    path('ingresar/', views.login_view, name='login'),
    path('salir/', views.logout_view, name='logout'),
    path('perfil/', views.onboarding_view, name='onboarding'),
    path('comida/', views.meal_add_view, name='meal_add'),
    path('comida/rapida/<slug:slug>/', views.meal_quick_add_view, name='meal_quick_add'),
    path('comida/<int:pk>/editar/', views.meal_edit_view, name='meal_edit'),
    path('comida/<int:pk>/eliminar/', views.meal_delete_view, name='meal_delete'),
    path('plan/', views.plan_view, name='plan'),
    path('progreso/', views.progress_view, name='progress'),
]
