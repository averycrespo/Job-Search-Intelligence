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
