from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Student, get_db
from app.schemas.phase1 import (
    StudentSessionRequest,
    StudentSessionResponse,
    StudentUpdatePreferences,
)

router = APIRouter(prefix="/api/students", tags=["students"])


@router.post("/session", response_model=StudentSessionResponse)
async def create_student_session(
    payload: StudentSessionRequest,
    db: AsyncSession = Depends(get_db),
):
    student = Student(
        display_name=payload.display_name.strip(),
        grade=payload.grade,
        reading_level=payload.reading_level,
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return StudentSessionResponse(
        student_id=student.id,
        display_name=student.display_name,
        grade=student.grade,
        reading_level=student.reading_level,  # type: ignore[arg-type]
    )


@router.get("/{student_id}", response_model=StudentSessionResponse)
async def get_student(student_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return StudentSessionResponse(
        student_id=student.id,
        display_name=student.display_name,
        grade=student.grade,
        reading_level=student.reading_level,  # type: ignore[arg-type]
    )


@router.patch("/{student_id}", response_model=StudentSessionResponse)
async def update_preferences(
    student_id: str,
    payload: StudentUpdatePreferences,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    student.reading_level = payload.reading_level
    await db.commit()
    await db.refresh(student)
    return StudentSessionResponse(
        student_id=student.id,
        display_name=student.display_name,
        grade=student.grade,
        reading_level=student.reading_level,  # type: ignore[arg-type]
    )
