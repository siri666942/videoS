"""Pydantic schemas used by API routes."""
from typing import List

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: str
    username: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class SearchRequest(BaseModel):
    query: str
    top_k: int = 10


class SearchResultItem(BaseModel):
    rank: int
    score: float
    video_name: str
    video_path: str
    start_time: float
    end_time: float
    display_time: str
    content_type: str
    text: str


class SearchResponse(BaseModel):
    success: bool
    message: str
    results: List[SearchResultItem] = Field(default_factory=list)


class IndexStats(BaseModel):
    status: str
    total_vectors: int
    dimension: int
    content_type_distribution: dict = Field(default_factory=dict)
    video_distribution: dict = Field(default_factory=dict)


class ProcessingStatus(BaseModel):
    task_id: str
    status: str
    progress: float
    message: str
