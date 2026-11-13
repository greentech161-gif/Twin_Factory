from django.shortcuts import render,redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import json
from django.http import JsonResponse
from .ai_service import ask_gemini_assistant
from .models import ProductionLine, Equipment , Sensor , Factory
from django.db.models import Count
from .alerts_views import unread_count

def landing(request):
    if request.user.is_authenticated:
        return redirect('home:dashboard')
    return render(request, 'home/landing.html')

@login_required
def dashboard(request):
      if Factory.objects.filter(user=request.user).count()==0:
          return redirect('home:add_factory')
      context = {
        'alerts_count': unread_count(request.user),
        'devices_count': 14,
        'monthly_usage': '1,240',
        'equipment_count': 14,
        'lines_count': 3,
        'last_invoice': '3,420',
    }
      return render(request, 'home/dashboard.html', context)

@login_required
def add_line(request):
    if request.method == 'POST':
        line_name = request.POST.get('line_name')
        line_location = request.POST.get('line_location')
        factory_id = request.POST.get('factory_id') 
        selected_equipment_ids = request.POST.getlist('equipment') 
        action = request.POST.get('action') 

        if not line_name:
            messages.error(request, 'اسم خط الإنتاج مطلوب.')
            return redirect('home:add_line') 
        
        selected_factory = Factory.objects.filter(id=factory_id).first()   
        new_line = ProductionLine.objects.create(
            name=line_name,
            location=line_location,
            factory=selected_factory
        )

        if selected_equipment_ids:
            Equipment.objects.filter(id__in=selected_equipment_ids).update(production_line=new_line)

        messages.success(request, 'تم إنشاء خط الإنتاج بنجاح.')
        return redirect('home:dashboard')
       
    free_equipment = Equipment.objects.filter(production_line__isnull=True)
    factories = Factory.objects.filter(user= request.user) 
    
    context = {
        'free_equipment': free_equipment,
        'factories': factories
    }
    return render(request, 'home/add_line.html', context)


@login_required
def add_equipment(request):
     if request.method == 'POST':
        eq_name = request.POST.get('eq_name')
        eq_code = request.POST.get('eq_code')
        eq_type = request.POST.get('eq_type')
        eq_line_id = request.POST.get('eq_line') 
        eq_location = request.POST.get('eq_location')
        eq_power = request.POST.get('eq_power')
        eq_date = request.POST.get('eq_date')
        dev_id = request.POST.get('device_id')
        dev_method = request.POST.get('device_method')
        dev_address = request.POST.get('device_address')

        if not eq_name:
            messages.error(request, 'اسم المعدة مطلوب.')
            return redirect('home:add_equipment')

        production_line = None
        if eq_line_id:
            production_line = ProductionLine.objects.filter(id=eq_line_id).first()

        new_equipment = Equipment.objects.create(
            name=eq_name,
            code=eq_code,
            equipment_type=eq_type,
            location=eq_location,
            power_kw=eq_power if eq_power else None,
            installation_date=eq_date if eq_date else None,
            production_line=production_line,
            device_id=dev_id,
            device_method=dev_method,
            device_address=dev_address if dev_method != 'manual' else None
        )

        sensor_signals = request.POST.getlist('sensor_signal')
        sensor_names = request.POST.getlist('sensor_name')
        sensor_kinds = request.POST.getlist('sensor_kind')
        sensor_units = request.POST.getlist('sensor_unit')
        sensor_models = request.POST.getlist('sensor_model')

        for i in range(len(sensor_names)):
            if sensor_names[i].strip(): 
                Sensor.objects.create(
                    equipment=new_equipment,
                    signal_type=sensor_signals[i],
                    name=sensor_names[i],
                    measurement_type=sensor_kinds[i],
                    unit=sensor_units[i],
                    sensor_model=sensor_models[i]
                )

        messages.success(request, 'تم حفظ المعدة وحساساتها بنجاح.')
        return redirect('home:dashboard')

     lines = ProductionLine.objects.all()
     context = {
        'lines': lines,
        'selected_line': request.GET.get('selected_line', ''), 
    }
     return render(request, 'home/add_equipment.html', context)


@login_required
def equipment_list(request):
    equipments = Equipment.objects.select_related(
        'production_line'
    ).order_by('-created_at')

    production_lines = ProductionLine.objects.select_related(
        'factory'
    ).annotate(
        equipment_count=Count('equipments')
    ).order_by('name')

    context = {
        'equipments': equipments,
        'equipment_count': equipments.count(),
        'production_lines': production_lines,
    }

    return render(request, 'home/equipment.html', context)


@login_required
def services_list(request):
    return render(request, 'home/services.html')

@login_required
def realtime_data(request):
    return render(request, 'home/realtime_data.html')

@login_required
def ai_assistant(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '')
            ai_response_text = ask_gemini_assistant(user_message)
           # Return the response without needing to reload the page
            return JsonResponse({'status': 'success', 'response': ai_response_text})

        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
            
    return render(request, 'home/ai_assistant.html')


@login_required
def add_factory(request):
    if request.method == 'POST':
        factory_name = request.POST.get('factory_name')
        factory_location = request.POST.get('factory_location')

        if not factory_name:
            messages.error(request, 'اسم المصنع مطلوب.')
            return redirect('home:add_factory')

        Factory.objects.create(
            name=factory_name,
            location=factory_location,
            user=request.user 
        )
        messages.success(request, 'تم إنشاء مصنعك بنجاح! يمكنك الآن إضافة خطوط الإنتاج.')
        return redirect('home:dashboard')

    return render(request, 'home/add_factory.html')


@login_required
def super_admin(request):     
    return render(request, 'home/super_admin.html')