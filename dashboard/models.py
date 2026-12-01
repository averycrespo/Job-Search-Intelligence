from django.db import models

# Create your models here.
class Job(models.Model):
    title = models.CharField(max_length=255)
    company = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    
    description = models.TextField()

    # source = models.CharField(max_length=50)
    source = models.CharField(max_length=50, default="Manual")

    url = models.URLField(max_length=1000)
    date_posted = models.DateField(null=True, blank=True)
    created_at = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.company}"