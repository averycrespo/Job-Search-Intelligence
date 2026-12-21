from textwrap import shorten
from django.core.management.base import BaseCommand, CommandError
from dashboard.management.commands.index_jobs_for_search import EMBEDDING_MODEL
from dashboard.models import Job, JobSearchDocument
from dashboard.views import filter_jobs_by_source

def find_jobs(query, *, title="", location="", source=""):
    jobs = Job.objects.all()

    if title:
        jobs = jobs.filter(title__icontains=title)

    if location:
        jobs = jobs.filter(location=location)

    jobs, _ = filter_jobs_by_source(jobs, source.strip())

    documents = list(
        JobSearchDocument.objects.filter(
            job__in=jobs,
            embedding_model=EMBEDDING_MODEL,
        )
        .select_related("job")
        .order_by("job_id")
    )

    if not documents:
        return []

    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise CommandError(
            "Install sentence-transformers in your Django Environment"
        ) from error

    encoder = SentenceTransformer(EMBEDDING_MODEL, device="cpu")
    query_embedding = encoder.encode(
        query, normalize_embeddings=True
    ).tolist()

    ranked = []
    for document in documents:
        score = sum(
            query_value * document_value
            for query_value, document_value in zip(
                query_embedding, document.embedding, strict=True
            )
        )
        ranked.append((score, document))

    ranked.sort(key=lambda match: match[0], reverse=True)
    return ranked[:5]



class Command(BaseCommand):
    help = "Find the five saved job postings most similar to a search phrase"

    def add_arguments(self, parser):
        parser.add_argument("query", help="Describe the work you want to find.")
        parser.add_argument("--title", default="", help="Match part of a job title.")
        parser.add_argument("--location", default="", help="Match a saved location")
        parser.add_argument("--source", default="", help="Match a dashboard source")

    def handle(self, *args, **options):
        query = options["query"].strip()
        if not query:
            raise CommandError("Enter a search phrase")

        ranked = find_jobs(
            query,
            title=options["title"].strip(),
            location=options["location"].strip(),
            source=options["source"].strip()
        )

        if not ranked:
            self.stdout.write("No indexed postings match those filters")

        for rank, (score, document) in enumerate(ranked[:5], start=1):
            job = document.job
            indexed_title, _, description = document.text.partition("\n\n")
            excerpt = shorten(description or indexed_title, width=240, placeholder="...")

            self.stdout.write(f"{rank}. {job.title} | {job.company} | {score:.3f}")
            self.stdout.write(f"   {excerpt}")
            self.stdout.write(f"   {job.url}")