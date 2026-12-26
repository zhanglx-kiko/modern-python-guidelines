"""Django ORM boundaries on a temporary SQLite file, including async access."""

import asyncio
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import django
from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.exceptions import SynchronousOnlyOperation
from django.db import IntegrityError, connection, connections, models, transaction
from django.http import HttpRequest, JsonResponse
from django.test import AsyncClient
from django.test.utils import CaptureQueriesContext
from django.urls import path


def check_django() -> None:
    with TemporaryDirectory() as directory:
        database = Path(directory) / "orders.sqlite3"
        settings.configure(
            DATABASES={
                "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": database}
            },
            SECRET_KEY=secrets.token_hex(32),
            ALLOWED_HOSTS=["testserver"],
            ROOT_URLCONF=__name__,
        )
        django.setup()

        class Order(models.Model):
            boxes = models.IntegerField()

            class Meta:
                app_label = "handbook"
                db_table = "orders"

        with connection.schema_editor() as editor:
            editor.create_model(Order)

        def write_order(key: int) -> None:
            with transaction.atomic():
                Order.objects.create(id=key, boxes=7)
                Order.objects.create(id=1, boxes=9)

        async def submit(request: HttpRequest) -> JsonResponse:
            try:
                await sync_to_async(write_order)(int(request.POST["key"]))
            except IntegrityError:
                return JsonResponse({"error": "duplicate"}, status=409)
            row = await Order.objects.aget(pk=1)
            return JsonResponse({"boxes": row.boxes}, status=201)

        global urlpatterns
        urlpatterns = [path("orders/", submit)]

        async def requests() -> None:
            client = AsyncClient()
            first = await client.post("/orders/", {"key": "2"})
            assert first.status_code == 201 and first.json() == {"boxes": 9}
            second = await client.post("/orders/", {"key": "3"})
            assert second.status_code == 409 and second.json() == {"error": "duplicate"}
            with TestCase().assertRaises(SynchronousOnlyOperation):
                list(Order.objects.all())
            await sync_to_async(connections.close_all)()

        try:
            asyncio.run(requests())
            with closing(sqlite3.connect(database)) as reader:
                rows = reader.execute(
                    "SELECT id, boxes FROM orders ORDER BY id"
                ).fetchall()
                assert rows == [(1, 9), (2, 7)]
            with CaptureQueriesContext(connection) as queries:
                query = Order.objects.filter(boxes__gt=0).order_by("id")
                page = query[:10]
                assert len(queries) == 0
                assert [row.pk for row in page[::2]] == [1]
                assert len(queries) == 1
                assert [row.pk for row in query] == [1, 2]
                assert len(queries) == 2
                assert isinstance(query[:10], list) and query[0].boxes == 9
                assert len(queries) == 2
        finally:
            connections.close_all()
