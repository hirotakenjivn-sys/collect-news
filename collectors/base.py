from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import logging


@dataclass
class CollectedArticle:
    url: str
    title: str
    content: Optional[str] = None
    author: Optional[str] = None
    image_url: Optional[str] = None
    published_at: Optional[str] = None
    engagement_score: int = 0


class BaseCollector(ABC):
    def __init__(self, source_id: int, url: str, config: dict):
        self.source_id = source_id
        self.url = url
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def collect(self) -> list[CollectedArticle]:
        ...
