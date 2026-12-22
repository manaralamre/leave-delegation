from django import forms

from .models import Delegation, Employee


class DelegationForm(forms.ModelForm):
    class Meta:
        model = Delegation
        fields = ["delegate", "start_date", "return_date"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "return_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, manager, today, lang, **kwargs):
        super().__init__(*args, instance=Delegation(manager=manager), **kwargs)
        self.today = today
        delegate = self.fields["delegate"]
        delegate.queryset = Employee.objects.filter(role=Employee.Role.MANAGER)
        delegate.label_from_instance = lambda e: e.name_ar if lang == "ar" else e.name_en
        delegate.empty_label = "—"
        for field in self.fields.values():
            field.error_messages = {
                "required": "err_required",
                "invalid": "err_invalid",
                "invalid_choice": "err_not_manager",
            }

    def clean_start_date(self):
        start = self.cleaned_data["start_date"]
        if start < self.today:
            raise forms.ValidationError("err_past")
        return start
