# core/management/commands/ingest_data.py

import os
import pandas as pd
from django.core.management.base import BaseCommand
from langchain_community.document_loaders import DataFrameLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# --- CONFIGURATION (adjust if needed) ---
CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "medicines.csv")
PERSIST_DIRECTORY = os.path.join(os.path.dirname(__file__), "..", "..", "..", "db", "chroma")
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class Command(BaseCommand):
    help = 'Ingest MedEasy medicines CSV into Chroma vector database'

    def handle(self, *args, **options):
        # 1. Check if CSV exists
        if not os.path.exists(CSV_PATH):
            self.stdout.write(self.style.ERROR(
                f"CSV file not found!\n"
                f"Expected location: {CSV_PATH}\n\n"
                f"Please download the dataset from:\n"
                f"https://www.kaggle.com/datasets/toriqulstu/all-medicine-and-drug-price-data20k-bangladesh\n"
                f"And place it as: data/medicines.csv in your project root."
            ))
            return

        # 2. Load CSV safely
                # 2. Load CSV safely - with better error handling & encoding fallback
        try:
            # Try common encodings
            encodings = ['utf-8', 'latin1', 'iso-8859-1', 'cp1252']
            df = None
            for enc in encodings:
                try:
                    df = pd.read_csv(CSV_PATH, encoding=enc, low_memory=False)
                    self.stdout.write(self.style.SUCCESS(f"Loaded with encoding: {enc}"))
                    break
                except Exception as e:
                    self.stdout.write(f"Tried {enc}... failed: {str(e)[:100]}")
            
            if df is None:
                raise Exception("All encoding attempts failed")

            self.stdout.write(self.style.SUCCESS(f"Loaded {len(df)} rows from CSV"))
            print("First few column names:", list(df.columns[:10]))  # Debug: show columns

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error reading CSV: {str(e)}"))
            return

        if df.empty or len(df.columns) == 0:
            self.stdout.write(self.style.ERROR(
                "CSV has no data or no columns!\n"
                "Please verify the file is a valid CSV with headers and rows."
            ))
            return

        # 3. Create rich content for embedding
        def make_content(row):
            parts = []
            for field in ['Brand Name', 'Generic Name', 'Strength', 'Dosage Form', 'Company Name',
                          'Indications', 'Dosage & Administration', 'Side Effects', 'Precautions & Contraindications']:
                value = row.get(field)
                if pd.notna(value) and str(value).strip():
                    parts.append(f"{field}: {str(value).strip()}")
            return "\n".join(parts)

        df['content'] = df.apply(make_content, axis=1)

        # Remove empty contents
        df = df[df['content'].str.strip() != '']
        if df.empty:
            self.stdout.write(self.style.ERROR("No valid medicine entries found after processing!"))
            return

        # 4. Load into LangChain
        loader = DataFrameLoader(df, page_content_column="content")
        documents = loader.load()

        # Add metadata
        for i, doc in enumerate(documents):
            doc.metadata = {
                "source": "MedEasy Bangladesh Medicine Dataset",
                "brand_name": str(df.iloc[i].get('Brand Name', 'Unknown')),
                "generic_name": str(df.iloc[i].get('Generic Name', 'Unknown')),
            }

        # 5. Split large documents
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        splits = text_splitter.split_documents(documents)
        self.stdout.write(f"Created {len(splits)} chunks")

        # 6. Create embeddings & vector store
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

        # Create directory if not exists
        os.makedirs(PERSIST_DIRECTORY, exist_ok=True)

        Chroma.from_documents(
            documents=splits,
            embedding=embeddings,
            persist_directory=PERSIST_DIRECTORY
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully ingested {len(df)} medicines ({len(splits)} chunks) into Chroma DB!\n"
                f"Vector DB saved at: {PERSIST_DIRECTORY}"
            )
        )