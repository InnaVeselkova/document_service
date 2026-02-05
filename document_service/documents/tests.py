import pytest

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from users.models import User
from .models import Document
from .serializers import DocumentSerializer
from .tasks import send_notification_email
from users.admin import DocumentAdmin
from django.contrib.admin.sites import AdminSite
from django.test import Client
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_create_document():
    user = User.objects.create_user(email="test@example.com", password="password")
    file = SimpleUploadedFile("file.txt", b"file_content")
    doc = Document.objects.create(owner=user, file=file)

    assert doc.owner == user
    assert doc.status == "pending"
    assert doc.reason == "" or doc.reason is None
    assert str(doc) == f"{user.email} - document/file.txt"


@pytest.mark.django_db
def test_change_status_and_reason():
    user = User.objects.create_user(email="test2@example.com", password="password")
    file = SimpleUploadedFile("file2.txt", b"content")
    doc = Document.objects.create(owner=user, file=file)

    doc.status = "approved"
    doc.reason = ""
    doc.save()

    doc.refresh_from_db()
    assert doc.status == "approved"

    doc.status = "rejected"
    doc.reason = "Некорректный формат"
    doc.save()

    doc.refresh_from_db()
    assert doc.status == "rejected"
    assert doc.reason == "Некорректный формат"


@pytest.mark.django_db
def test_create_document_with_serializer():
    user = User.objects.create_user(email="test@example.com", password="password")
    file = SimpleUploadedFile("file.txt", b"file_content")

    serializer = DocumentSerializer(data={"file": file}, context={"request": type("Request", (), {"user": user})()})
    assert serializer.is_valid(), serializer.errors
    doc = serializer.save()

    assert doc.owner == user
    assert doc.status == "pending"
    assert doc.reason in ["", None]
    assert str(doc) == f"{user.email} - document/file.txt"


@pytest.mark.django_db
def test_send_notification_email_task():
    result = send_notification_email.apply(args=["Subject Test", "Message Test", ["to@example.com"]])
    assert result.get(timeout=10) == "Email sent"


@pytest.mark.django_db
def test_approve_documents_action():
    user = User.objects.create_user(email="user@example.com", password="pass")
    doc1 = Document.objects.create(owner=user, status="pending")
    doc2 = Document.objects.create(owner=user, status="pending")

    model_admin = DocumentAdmin(Document, AdminSite())

    client = Client()
    client.force_login(user)
    request = client.get("/").wsgi_request
    request.user = user

    queryset = Document.objects.filter(id__in=[doc1.id, doc2.id])
    model_admin.approve_documents(request, queryset)

    assert all(doc.status == "approved" for doc in Document.objects.filter(id__in=[doc1.id, doc2.id]))


@pytest.mark.django_db
def test_reject_documents_action():
    user = User.objects.create_user(email="user2@example.com", password="pass")
    doc = Document.objects.create(owner=user, status="pending")

    model_admin = DocumentAdmin(Document, AdminSite())

    client = Client()
    client.force_login(user)
    request = client.get("/").wsgi_request
    request.user = user

    queryset = Document.objects.filter(id=doc.id)
    model_admin.reject_documents(request, queryset)

    doc.refresh_from_db()

    assert doc.status == "rejected"
    assert doc.reason == "Документ отклонен администратором"


@pytest.mark.django_db
def test_get_queryset_filters_by_owner():
    u1 = User.objects.create_user(email="user@example.com", password="pass")
    u2 = User.objects.create_user(email="user2@example.com", password="pass")

    Document.objects.create(owner=u1, status="pending")
    Document.objects.create(owner=u2, status="pending")

    client = APIClient()
    client.force_authenticate(user=u1)

    url = reverse("document-list")
    resp = client.get(url)
    assert resp.status_code == 200

    data = resp.json()
    returned_ids = {item["id"] for item in data}
    allowed_ids = set(Document.objects.filter(owner=u1).values_list("id", flat=True))
    assert returned_ids.issubset(allowed_ids)


@pytest.mark.django_db
def test_perform_create_sets_owner():
    user = User.objects.create_user(email="creator@example.com", password="pass")

    client = APIClient()
    client.force_authenticate(user=user)

    url = reverse("document-list")
    uploaded_file = SimpleUploadedFile("TestDoc.txt", b"Hello world!", content_type="text/plain")
    data = {
        "file": uploaded_file,
    }

    resp = client.post(url, data, format="multipart")

    assert resp.status_code in (200, 201)

    doc = Document.objects.filter(owner=user).first()
    assert resp.status_code in (status.HTTP_200_OK, status.HTTP_201_CREATED)
    assert doc is not None
    assert doc.owner == user
    assert doc.status == "pending"
    assert doc.reason in (None, "")


@pytest.mark.django_db
def test_perform_destroy_own_deletes():
    user = User.objects.create_user(email="owner@example.com", password="pass")
    doc = Document.objects.create(owner=user, status="pending")

    client = APIClient()
    client.force_authenticate(user=user)

    url = reverse("document-detail", kwargs={"pk": doc.pk})
    resp = client.delete(url)
    assert resp.status_code in (200, 204)

    assert not Document.objects.filter(pk=doc.pk).exists()


@pytest.mark.django_db
def test_perform_destroy_other_raises_permission_denied():
    owner = User.objects.create_user(email="owner@example.com", password="pass")
    other = User.objects.create_user(email="other@example.com", password="pass")
    doc = Document.objects.create(owner=owner, status="pending")

    client = APIClient()
    client.force_authenticate(user=other)

    url = reverse("document-detail", kwargs={"pk": doc.pk})
    resp = client.delete(url)
    assert resp.status_code == 404
