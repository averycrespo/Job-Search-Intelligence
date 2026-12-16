from django.db import models

class Skill(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True
    )
    
    def __str__(self):
        return self.name


class Job(models.Model):
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    
    description = models.TextField()

    source = models.CharField(max_length=50, default="Manual")

    url = models.URLField(max_length=1000, unique=True)
    date_posted = models.DateField(null=True, blank=True)
    created_at = models.DateField(auto_now_add=True)

    skills = models.ManyToManyField(Skill, related_name="jobs", blank=True)

    def __str__(self):
        return f"{self.title} - {self.company}"

class JobSearchDocument(models.Model):
    job = models.OneToOneField(
        Job,
        on_delete=models.CASCADE,
        related_name="search_document"
    )
    text = models.TextField()
    embedding = models.JSONField()
    embedding_model = models.CharField(max_length=150)
    content_hash = models.CharField(max_length=64)

class IngestionRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Running",
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    source = models.CharField(max_length=50)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.RUNNING,
    )
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    added = models.PositiveIntegerField(default=0)
    updated = models.PositiveIntegerField(default=0)
    unchanged = models.PositiveIntegerField(default=0)
    skipped = models.PositiveIntegerField(default=0)
    detector_version = models.CharField(max_length=32, blank=True, default="")
    error_message = models.TextField(blank=True)

class PostingObservation(models.Model):
    run = models.ForeignKey(IngestionRun, on_delete=models.CASCADE, related_name="observations")

    job = models.ForeignKey(Job, on_delete=models.PROTECT, related_name="observations")

    skill_names = models.JSONField(default=list, blank=True)

    title_at_import = models.CharField(max_length=255, blank=True, default="")
    location_at_import = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["run", "job"],
                name="unique_job_per_ingestion_run"
            )
        ]
