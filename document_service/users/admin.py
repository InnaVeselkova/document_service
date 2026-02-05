from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import User
from documents.models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["id", "owner", "file_link", "status", "uploaded_at", "file_size"]
    list_filter = ["status", "uploaded_at", "owner"]
    search_fields = ["owner__email", "file__name"]
    readonly_fields = ["uploaded_at", "file_size"]
    actions = ["approve_documents", "reject_documents"]

    def file_link(self, obj):
        if obj.file:
            return format_html('<a href="{}" download>{}</a>', obj.file.url, obj.file.name)
        else:
            return "-"

    file_link.short_description = "Файл"
    file_link.admin_order_field = "file"

    def file_size(self, obj):
        size = obj.file.size
        if size < 1024:
            return f"{size} байт"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} КБ"
        else:
            return f"{size / (1024 * 1024):.1f} МБ"

    file_size.short_description = "Размер"

    def approve_documents(self, request, queryset):
        total = 0
        for doc in queryset:
            doc.status = "approved"
            doc.save()  # <--- Теперь сработает сигнал!
            total += 1
        self.message_user(request, f"{total} документов подтверждено.", messages.SUCCESS)

    approve_documents.short_description = "✅ Подтвердить"

    def reject_documents(self, request, queryset):
        total = 0
        for doc in queryset:
            doc.status = "rejected"
            doc.reason = "Документ отклонен администратором"  # <--- Добавь причину
            doc.save()  # <--- Теперь сработает сигнал!
            total += 1
        self.message_user(request, f"{total} документов отклонено.", messages.WARNING)

    reject_documents.short_description = "❌ Отклонить"


class DocumentInline(admin.TabularInline):
    model = Document
    extra = 0
    fields = ["file", "status", "uploaded_at", "reason"]
    readonly_fields = ["uploaded_at", "file"]
    can_delete = True
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False  # Нельзя добавлять документы из инлайна


class CustomUserAdmin(UserAdmin):
    model = User
    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
        "is_superuser",
        "documents_count",
        "pending_documents",
    )
    list_filter = ("is_staff", "is_active")
    ordering = ("email",)
    search_fields = ("email", "phone_number")
    inlines = [DocumentInline]

    actions = ["approve_all_documents", "reject_all_documents"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("phone_number",)}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login",)}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_active",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
    )

    def documents_count(self, obj):
        return format_html('<span style="color: blue; font-weight: bold;">{}</span>', obj.documents.count())

    documents_count.short_description = "Всего док."

    def pending_documents(self, obj):
        pending = obj.documents.filter(status="pending").count()
        if pending > 0:
            return format_html('<span style="color: red; font-weight: bold;">{} ⏳</span>', pending)
        return format_html('<span style="color: green;">{}</span>', "Нет")

    def approve_all_documents(self, request, queryset):
        total = 0
        for user in queryset:
            # Берем документы по одному
            pending_docs = user.documents.filter(status="pending")
            for doc in pending_docs:
                doc.status = "approved"
                doc.save()
                total += 1
        self.message_user(request, f"{total} документов подтверждено.", messages.SUCCESS)

    approve_all_documents.short_description = "✅ Подтвердить все документы"

    def reject_all_documents(self, request, queryset):
        total = 0
        for user in queryset:
            pending_docs = user.documents.filter(status="pending")
            for doc in pending_docs:
                doc.status = "rejected"
                doc.reason = "Документ отклонен администратором"
                doc.save()
                total += 1
        self.message_user(request, f"{total} документов отклонено.", messages.WARNING)

    reject_all_documents.short_description = "❌ Отклонить все документы"


admin.site.register(User, CustomUserAdmin)
