from __future__ import annotations

import asyncio
from dataclasses import dataclass

from app.application.model_manager import ModelManager
from app.core.config import Settings
from app.core.logging import get_logger
from app.domain.models import ProcessingTask
from app.pipelines.factory import PipelineFactory

logger = get_logger(__name__)


class QueueFullError(Exception):
    pass


@dataclass(slots=True)
class QueueItem:
    task: ProcessingTask
    future: asyncio.Future


class TaskOrchestrator:
    def __init__(self, settings: Settings, pipeline_factory: PipelineFactory, model_manager: ModelManager):
        self.settings = settings
        self.pipeline_factory = pipeline_factory
        self.model_manager = model_manager
        self.queue: asyncio.Queue[QueueItem] = asyncio.Queue(maxsize=settings.max_queue_size)
        self.cpu_semaphore = asyncio.Semaphore(settings.max_cpu_concurrency)
        self.gpu_semaphore = asyncio.Semaphore(settings.max_gpu_concurrency)
        self.global_semaphore = asyncio.Semaphore(settings.max_global_concurrency)
        self.workers: list[asyncio.Task] = []
        self._running = False

    @property
    def queue_size(self) -> int:
        return self.queue.qsize()

    @property
    def max_queue_size(self) -> int:
        return self.settings.max_queue_size

    @property
    def current_gpu_tasks(self) -> int:
        return max(0, self.settings.max_gpu_concurrency - self.gpu_semaphore._value)  # noqa: SLF001

    @property
    def current_cpu_tasks(self) -> int:
        return max(0, self.settings.max_cpu_concurrency - self.cpu_semaphore._value)  # noqa: SLF001

    @property
    def is_accepting_tasks(self) -> bool:
        return self._running and not self.queue.full()

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        for idx in range(self.settings.max_global_concurrency):
            worker = asyncio.create_task(self._worker_loop(idx), name=f"processor-worker-{idx}")
            self.workers.append(worker)
        logger.info("workers_started", count=len(self.workers))

    async def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        for worker in self.workers:
            worker.cancel()
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()
        logger.info("workers_stopped")

    async def submit(self, processing_task: ProcessingTask) -> dict:
        future = asyncio.get_running_loop().create_future()
        item = QueueItem(task=processing_task, future=future)

        if self.queue.full():
            raise QueueFullError("Processing queue is full")

        try:
            self.queue.put_nowait(item)
        except asyncio.QueueFull as exc:
            raise QueueFullError("Processing queue is full") from exc
        return await future

    async def _worker_loop(self, worker_id: int) -> None:
        while True:
            queue_item = await self.queue.get()
            try:
                result = await self._execute_task(queue_item.task)
                if not queue_item.future.done():
                    queue_item.future.set_result(result)
            except Exception as exc:
                if not queue_item.future.done():
                    queue_item.future.set_exception(exc)
                logger.exception("task_execution_failed", worker_id=worker_id, error=str(exc))
            finally:
                self.queue.task_done()

    async def _execute_task(self, task: ProcessingTask) -> dict:
        semaphore = self.gpu_semaphore if task.workload_type == "gpu" else self.cpu_semaphore
        force_standard = task.method_code == "VISION" and task.source.file_name.lower().endswith((
            ".csv",
            ".txt",
            ".xlsx",
            ".xls",
            ".docx",
            ".pptx",
        ))

        async with self.global_semaphore:
            async with semaphore:
                strategy = self.pipeline_factory.build_for(task.method_code, force_standard=force_standard)
                result = await strategy.process(task.source, task.output_format)
                self.model_manager.mark_model_loaded(task.method_code)
                return result
