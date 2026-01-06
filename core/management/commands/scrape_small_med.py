# core/management/commands/scrape_small_med.py
import asyncio
from django.core.management.base import BaseCommand
from langchain_community.document_loaders import PlaywrightURLLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import os

class Command(BaseCommand):
    help = 'Scrape few working MedEasy pages and store in Chroma'

    URLS = [
        "https://medeasy.health/medicines/prolaxan-10-billion-capsule",  # Works: Probiotic details
    "https://medeasy.health/medicines/sergel-20-mg-capsule",         # Works: Esomeprazole details
    "https://medeasy.health/medicines/sergel-20-mg-tablet",          # Alternative for Sergel
    "https://medeasy.health/medicines/azithromycin-200-mg-5-ml-powder-for-suspension",  # Azithromycin example
    "https://medeasy.health/medicines/euvax-b-20-mcg-ml-im-injection",  # Vaccine example
        # Add 3-5 more working ones you find manually
    ]

    def handle(self, *args, **options):
        loader = PlaywrightURLLoader(urls=self.URLS, remove_selectors=["header", "footer", "script"])
        docs = asyncio.run(loader.aload())

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        splits = text_splitter.split_documents(docs)

        embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

        Chroma.from_documents(
            documents=splits,
            embedding=embeddings,
            persist_directory="db/chroma"
        )

        self.stdout.write(self.style.SUCCESS(f"Stored {len(splits)} chunks from MedEasy pages"))