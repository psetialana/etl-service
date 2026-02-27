from __future__ import annotations

from app.adapters.model_adapters import LocalLLMAdapter, RemoteVLMAdapter
from app.adapters.ocr_adapters import RapidOCRAdapter, TesseractOCRAdapter
from app.adapters.text_extractors import StandardExtractor
from app.core.config import Settings
from app.domain.models import DocumentSource
from app.pipelines.base import PipelineStrategy


class StandardDocPipeline(PipelineStrategy):
    method_code = "STANDARD"

    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.extractor = StandardExtractor()

    @property
    def workload_type(self) -> str:
        return "cpu"

    async def extract_text(self, source: DocumentSource) -> str:
        return self.extractor.extract(source.file_name, source.content)


class MethodAPipeline(PipelineStrategy):
    method_code = "STANDARD"

    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.standard = StandardExtractor()
        self.ocr_engine = settings.ocr_engine
        self.tesseract = TesseractOCRAdapter()
        self.rapidocr = RapidOCRAdapter(settings.cuda_device)

    @property
    def workload_type(self) -> str:
        return "gpu" if self.ocr_engine == "rapidocr" else "cpu"

    async def extract_text(self, source: DocumentSource) -> str:
        name = source.file_name.lower()
        if name.endswith(".pdf"):
            return self.standard.extract(source.file_name, source.content)
        if self.ocr_engine == "rapidocr":
            return self.rapidocr.extract_text(source.content)
        return self.tesseract.extract_text(source.content)

    def _cuda_device(self) -> str | None:
        return self.settings.cuda_device if self.ocr_engine == "rapidocr" else None

    def _ocr_engine(self) -> str | None:
        return self.settings.ocr_engine


class MethodBPipeline(PipelineStrategy):
    method_code = "ENHANCED"

    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.standard = StandardExtractor()

    @property
    def workload_type(self) -> str:
        return "gpu"

    async def extract_text(self, source: DocumentSource) -> str:
        # Placeholder: replace with Docling VLM extraction on configured CUDA device.
        return self.standard.extract(source.file_name, source.content)

    def _model_name(self) -> str | None:
        return self.settings.enhanced_model_name

    def _cuda_device(self) -> str | None:
        return self.settings.cuda_device


class MethodCPipeline(PipelineStrategy):
    method_code = "INTELLIGENT"

    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.ocr = TesseractOCRAdapter()
        self.llm = LocalLLMAdapter(settings.intelligent_model_name, settings.cuda_device)

    @property
    def workload_type(self) -> str:
        return "gpu"

    async def extract_text(self, source: DocumentSource) -> str:
        ocr_text = self.ocr.extract_text(source.content)
        prompt = f"Extracted OCR text:\n{ocr_text}\n\nReturn cleaned document text."
        return await self.llm.infer(prompt)

    def _model_name(self) -> str | None:
        return self.settings.intelligent_model_name

    def _cuda_device(self) -> str | None:
        return self.settings.cuda_device

    def _ocr_engine(self) -> str | None:
        return "tesseract"


class MethodDPipeline(PipelineStrategy):
    method_code = "VISION"

    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.standard = StandardExtractor()
        self.remote_vlm = RemoteVLMAdapter(settings.vision_base_url, settings.vision_model_name)

    @property
    def workload_type(self) -> str:
        return "gpu"

    async def extract_text(self, source: DocumentSource) -> str:
        filename = source.file_name.lower()
        if any(filename.endswith(ext) for ext in (".csv", ".txt", ".xlsx", ".xls", ".docx", ".pptx")):
            return self.standard.extract(source.file_name, source.content)

        prompt = f"Extract document content from file: {source.file_name}."
        return await self.remote_vlm.infer(prompt)

    def _model_name(self) -> str | None:
        return self.settings.vision_model_name
