from hashlib import sha256
from django.core.management.base import BaseCommand, CommandError
from dashboard.models import Job, JobSearchDocument

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

class Command(BaseCommand):
    help = "Create or refresh searach embeddings for saved job postings."

    def handle(self, *args, **options):
        encoder = None
        indexed = 0
        unchanged = 0

        jobs = Job.objects.select_related("search_document").order_by("pk")

        for job in jobs.iterator():
            text = f"{job.title}\n\n{job.description}".strip()
            content_hash = sha256(text.encode("utf-8")).hexdigest()
            existing = getattr(job, "search_document", None)

            if (
                existing is not None
                and existing.content_hash == content_hash
                and existing.embedding_model == EMBEDDING_MODEL
            ):
                unchanged += 1
                continue

            if encoder is None:
                try:
                    from sentence_transformers import SentenceTransformer
                except ImportError as error:
                    raise CommandError(
                        "Install sentence-transformers in your Django environment."
                    ) from error

                encoder = SentenceTransformer(EMBEDDING_MODEL, device="cpu")

            embedding = encoder.encode(
                text,
                normalize_embeddings=True,
            ).tolist()

            JobSearchDocument.objects.update_or_create(
                job=job,
                defaults={
                    "text": text,
                    "embedding": embedding,
                    "embedding_model": EMBEDDING_MODEL,
                    "content_hash": content_hash,
                },
            )
            indexed += 1

        self.stdout.write(f"Indexed {indexed} jobs. Unchanged {unchanged}.")