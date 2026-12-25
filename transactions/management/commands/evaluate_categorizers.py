import json
from django.core.management.base import BaseCommand
from transactions.categorizer import evaluate

class Command(BaseCommand):
    help = "Evaluate both methods on the identical synthetic merchant-disjoint holdout."
    def handle(self, *args, **options):
        self.stdout.write(json.dumps(evaluate(), indent=2))
        self.stdout.write("Synthetic examples only; not evidence of real-world accuracy.")
