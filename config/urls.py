from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('tickets.urls')),
    path('', TemplateView.as_view(template_name='login.html'), name='home'),
    path('login.html', TemplateView.as_view(template_name='login.html')),
    path('forgot-password.html', TemplateView.as_view(template_name='forgot-password.html')),
    path('reset-password.html', TemplateView.as_view(template_name='reset-password.html')),
    path('changer-mot-de-passe.html', TemplateView.as_view(template_name='changer-mot-de-passe.html')),

    path('admin-dashboard.html', TemplateView.as_view(template_name='admin-dashboard.html')),
    path('employe-dashboard.html', TemplateView.as_view(template_name='employe-dashboard.html')),
    path('tech-dashboard.html', TemplateView.as_view(template_name='tech-dashboard.html')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)