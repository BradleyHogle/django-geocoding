from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


COORD_SCALE = 1_000_000


def to_e6(val):
    return int(round(val * COORD_SCALE))


class Location(models.Model):
    query_input = models.CharField(max_length=512, db_index=True)
    formatted_address = models.CharField(max_length=512)
    latitude = models.FloatField(
        db_index=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.FloatField(
        db_index=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    lat_e6 = models.BigIntegerField(editable=False, default=0)
    lng_e6 = models.BigIntegerField(editable=False, default=0)
    place_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["lat_e6", "lng_e6"], name="uniq_location_latlng_e6"),
            models.UniqueConstraint(fields=["query_input"], name="uniq_query_input"),
        ]
        indexes = [
            models.Index(fields=["lat_e6", "lng_e6"]),
        ]

    def __str__(self):
        return self.formatted_address

    def save(self, *args, **kwargs):
        self.query_input = self.query_input.lower()
        self.lat_e6 = to_e6(self.latitude)
        self.lng_e6 = to_e6(self.longitude)
        super().save(*args, **kwargs)
