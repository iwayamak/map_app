from django import forms


DYNAMIC_FIELD_PREFIX = "dyn__"


def dynamic_field_name(definition):
    return f"{DYNAMIC_FIELD_PREFIX}{definition.key}"


def get_active_definitions(domain_field_definition_model, target):
    return list(
        domain_field_definition_model.objects.filter(target=target, is_active=True).order_by("order", "id")
    )


def build_dynamic_form_field(definition):
    required = bool(definition.is_required)
    model = definition.__class__
    if definition.field_type == model.TYPE_TEXT:
        return forms.CharField(required=required, label=definition.label)
    if definition.field_type == model.TYPE_NUMBER:
        return forms.DecimalField(required=required, label=definition.label)
    if definition.field_type == model.TYPE_DATE:
        return forms.DateField(
            required=required,
            label=definition.label,
            widget=forms.DateInput(attrs={"type": "date"}),
        )
    if definition.field_type == model.TYPE_BOOLEAN:
        return forms.BooleanField(required=False, label=definition.label)
    if definition.field_type == model.TYPE_SELECT:
        choices = [(choice, choice) for choice in (definition.choices_json or [])]
        return forms.ChoiceField(required=required, label=definition.label, choices=choices)
    if definition.field_type == model.TYPE_MULTISELECT:
        choices = [(choice, choice) for choice in (definition.choices_json or [])]
        return forms.MultipleChoiceField(
            required=required,
            label=definition.label,
            choices=choices,
            widget=forms.CheckboxSelectMultiple,
        )
    return None


def build_dynamic_form_fields(form, definitions, custom_data):
    field_names = []
    for definition in definitions:
        field_name = dynamic_field_name(definition)
        initial = (custom_data or {}).get(definition.key)
        field = build_dynamic_form_field(definition)
        if field is None:
            continue

        form.fields[field_name] = field
        if initial is not None:
            form.fields[field_name].initial = initial
        field_names.append(field_name)

    return field_names


def extract_dynamic_cleaned_data(cleaned_data, definitions):
    result = {}
    for definition in definitions:
        field_name = dynamic_field_name(definition)
        value = cleaned_data.get(field_name)
        if value in (None, "", []):
            continue
        model = definition.__class__
        if definition.field_type == model.TYPE_NUMBER:
            result[definition.key] = float(value)
        elif definition.field_type == model.TYPE_DATE:
            result[definition.key] = value.isoformat()
        elif definition.field_type == model.TYPE_BOOLEAN:
            result[definition.key] = bool(value)
        elif definition.field_type == model.TYPE_MULTISELECT:
            result[definition.key] = list(value)
        else:
            result[definition.key] = value
    return result


def build_dynamic_admin_bases(
    *, target, get_active_definitions, build_dynamic_form_fields, extract_dynamic_cleaned_data,
    build_dynamic_form_field, include_dynamic_declared_fields,
):
    """Bind one set of domain fields to an admin and its form without querying at import time."""
    if include_dynamic_declared_fields and build_dynamic_form_field is None:
        raise ValueError("build_dynamic_form_field is required when include_dynamic_declared_fields is enabled.")

    class DynamicModelForm(forms.ModelForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.dynamic_definitions = get_active_definitions(target)
            data = self.instance.custom_data
            self.dynamic_field_names = build_dynamic_form_fields(
                self, self.dynamic_definitions, data if isinstance(data, dict) else {}
            )

        def clean(self):
            cleaned = super().clean()
            cleaned["custom_data"] = extract_dynamic_cleaned_data(cleaned, self.dynamic_definitions)
            return cleaned

        def save(self, commit=True):
            instance = super().save(commit=False)
            instance.custom_data = self.cleaned_data.get("custom_data", {})
            if commit:
                instance.save()
                self.save_m2m()
            return instance

    class DynamicFieldsAdminMixin:
        def get_fieldsets(self, request, obj=None):
            fieldsets = tuple(super().get_fieldsets(request, obj))
            names = tuple(dynamic_field_name(d) for d in get_active_definitions(target))
            if not names:
                return fieldsets
            return (*fieldsets, ("追加項目", {
                "fields": names,
                "classes": ("wide",),
                "description": "ドメイン項目定義に基づく追加入力項目です。",
            }))

        def get_form(self, request, obj=None, change=False, **kwargs):
            if include_dynamic_declared_fields:
                fields = {}
                for definition in get_active_definitions(target):
                    field = build_dynamic_form_field(definition)
                    if field is not None:
                        fields[dynamic_field_name(definition)] = field
                if fields:
                    name = self.form.__name__.removesuffix("Form") + "DynamicForm"
                    kwargs["form"] = type(name, (self.form,), fields)
            return super().get_form(request, obj, change, **kwargs)

    return DynamicModelForm, DynamicFieldsAdminMixin
