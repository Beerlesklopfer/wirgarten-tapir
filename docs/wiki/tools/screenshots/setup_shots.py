import datetime
from decimal import Decimal

from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends.db import SessionStore

from tapir.configuration.models import TapirParameter
from tapir.farming.models import Crop, ShareContent
from tapir.farming.services.template_importer import FarmingTemplateImporter
from tapir.wirgarten.models import Member, Product

TapirParameter.objects.filter(
    key__in=["wirgarten.farming.enabled", "wirgarten.jokers.enabled"]
).update(value="True")
FarmingTemplateImporter.import_templates()

year = datetime.date.today().year
contents = {
    "Möhre": "0.5",
    "Kopfsalat": "1",
    "Kartoffel": "1",
    "Zucchini": "0.5",
    "Mangold": "0.25",
}
for product in Product.objects.filter(type__name__icontains="ernte", deleted=False)[:3]:
    for crop_name, qty in contents.items():
        crop = Crop.objects.filter(name=crop_name).first()
        if crop:
            ShareContent.objects.get_or_create(
                product=product,
                crop=crop,
                defaults=dict(
                    valid_from=datetime.date(year, 1, 1),
                    valid_to=datetime.date(year + 1, 12, 31),
                    quantity_per_share=Decimal(qty),
                ),
            )


def session_for(user):
    s = SessionStore()
    s[SESSION_KEY] = str(user.pk)
    s[BACKEND_SESSION_KEY] = "allauth.account.auth_backends.AuthenticationBackend"
    s[HASH_SESSION_KEY] = user.get_session_auth_hash()
    s.create()
    return s.session_key


admin = Member.objects.get(email="roberto.cortes@example.com")
member = (
    Member.objects.filter(is_superuser=False, subscription__isnull=False)
    .distinct()
    .order_by("last_name")
    .first()
)
print("ADMIN", session_for(admin), admin.id)
print("MEMBER", session_for(member), member.id, member.first_name)
print(
    "products",
    list(
        Product.objects.filter(type__name__icontains="ernte").values_list(
            "name", flat=True
        )
    ),
)
