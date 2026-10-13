from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required


def landing(request):
    if request.user.is_authenticated:
        return redirect('home:dashboard')
    return render(request, 'home/landing.html')


@login_required
def dashboard(request):
      context = {
        'alerts_count': 3,        
        'devices_count': 14,
        'monthly_usage': '1,240',
        'equipment_count': 14,
        'lines_count': 3,
        'last_invoice': '3,420',
    }
      return render(request, 'home/dashboard.html', context)
