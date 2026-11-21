from django import forms
from django.db.models import Q

from home.models import Equipment

from .models import Complaint

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5MB


class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ["equipment", "title", "description", "priority", "image"]
        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "مثال: صوت غير طبيعي في المحرك",
                "maxlength": 200,
            }),
            "description": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "اشرح المشكلة بالتفصيل: متى بدأت؟ وماذا لاحظت؟",
            }),
            "priority": forms.RadioSelect(),
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # عرض معدات مصنع المستخدم أو المعدات غير المرتبطة بخط إنتاج
        equipment_qs = Equipment.objects.none()
        if user is not None:
            equipment_qs = Equipment.objects.filter(
                Q(production_line__factory__user=user) | Q(production_line__isnull=True)
            ).order_by("name")
        self.fields["equipment"].queryset = equipment_qs
        self.fields["equipment"].required = True
        self.fields["equipment"].empty_label = "اختر المعدة"
        self.fields["priority"].initial = Complaint.Priority.MEDIUM

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and hasattr(image, "size") and image.size > MAX_IMAGE_SIZE:
            raise forms.ValidationError("حجم الصورة كبير، الحد الأقصى 5 ميجابايت.")
        return image