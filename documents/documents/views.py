import os
import json

from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Document
from .Extractor import extract_text
from .services import analyze_document


class DocumentUploadAPIView(APIView):

    ALLOWED_EXTENSIONS = {
        ".pdf": "pdf",
        ".docx": "docx",
        ".txt": "txt",
    }

    def post(self, request):

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            return Response(
                {
                    "error": "No file provided."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get uploaded file name
        filename = uploaded_file.name

        # Get file extension
        extension = os.path.splitext(filename)[1].lower()

        # Validate file type
        if extension not in self.ALLOWED_EXTENSIONS:
            return Response(
                {
                    "error": "Only PDF, DOCX and TXT files are allowed."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save document in database
        document = Document.objects.create(
            file=uploaded_file,
            original_filename=filename,
            file_type=self.ALLOWED_EXTENSIONS[extension],
            file_size=uploaded_file.size,
            status="processing"
        )

        try:

            # Extract text from document
            text = extract_text(
                document.file.path,
                document.file_type
            )

            # Check empty document
            if not text.strip():

                document.status = "failed"
                document.error_message = (
                    "The document contains no readable text."
                )
                document.save()

                return Response(
                    {
                        "filename": filename,
                        "error": "Empty document."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Save extracted text
            document.extracted_text = text
            document.save()

            # Send extracted text to LLM
            result = analyze_document(text)

            # Save LLM response
            document.llm_response = result
            document.status = "completed"
            document.processed_at = timezone.now()

            document.save()

            # Successful response
            return Response(
                {
                    "message": "Document processed successfully.",
                    "document_id": document.id,
                    "filename": document.original_filename,
                    "file_type": document.file_type,
                    "file_size": document.file_size,
                    "status": document.status,
                    "result": result
                },
                status=status.HTTP_201_CREATED
            )

        except json.JSONDecodeError:

            document.status = "failed"
            document.error_message = (
                "LLM returned invalid JSON."
            )
            document.save()

            return Response(
                {
                    "filename": filename,
                    "error": "Invalid JSON response from LLM."
                },
                status=status.HTTP_502_BAD_GATEWAY
            )

        except Exception as e:

            document.status = "failed"
            document.error_message = str(e)
            document.save()

            return Response(
                {
                    "filename": filename,
                    "error": "Document processing failed.",
                    "details": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DocumentListAPIView(APIView):

    def get(self, request):

        documents = Document.objects.all().order_by("-created_at")

        data = []

        for document in documents:

            data.append(
                {
                    "id": document.id,
                    "filename": document.original_filename,
                    "file_type": document.file_type,
                    "file_size": document.file_size,
                    "status": document.status,
                    "created_at": document.created_at,
                    "processed_at": document.processed_at,
                }
            )

        return Response(data)


class DocumentDetailAPIView(APIView):

    def get(self, request, pk):

        document = get_object_or_404(
            Document,
            pk=pk
        )

        return Response(
            {
                "id": document.id,
                "filename": document.original_filename,
                "file_type": document.file_type,
                "file_size": document.file_size,
                "status": document.status,
                "extracted_text": document.extracted_text,
                "llm_response": document.llm_response,
                "error": document.error_message,
                "created_at": document.created_at,
                "processed_at": document.processed_at,
            }
        )