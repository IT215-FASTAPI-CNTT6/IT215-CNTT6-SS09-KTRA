from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="Elearning Course API")

courses_db = [
    {
        "id": 1,
        "course_name": "FastAPI Masterclass",
        "duration_hours": 32,
        "price": 1500000,
        "status": "active",
        "created_at": "2026-07-01T02:00:00Z",
    },
    {
        "id": 2,
        "course_name": "NextJS Next-Level",
        "duration_hours": 45,
        "price": 1800000,
        "status": "active",
        "created_at": "2026-07-01T03:15:00Z",
    },
]


class CourseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    course_name: str = Field(..., min_length=5)
    duration_hours: int = Field(..., gt=0)
    price: int = Field(..., ge=0)


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_response(
    request: Request,
    status_code: int,
    message: str,
    data: Any = None,
    error: Any = None,
) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": utc_timestamp(),
        "path": request.url.path,
    }


def json_api_response(
    request: Request,
    status_code: int,
    message: str,
    data: Any = None,
    error: Any = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=build_response(
            request=request,
            status_code=status_code,
            message=message,
            data=data,
            error=error,
        ),
        media_type="application/json; charset=utf-8",
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    return json_api_response(
        request=request,
        status_code=exc.status_code,
        message=detail.get("message", "Yêu cầu không hợp lệ!"),
        error=detail.get("error", exc.detail),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return json_api_response(
        request=request,
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Lỗi: Dữ liệu đầu vào không hợp lệ!",
        error=exc.errors(),
    )


@app.get("/courses")
async def get_courses(request: Request) -> JSONResponse:
    return json_api_response(
        request=request,
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách khóa học thành công!",
        data=courses_db,
    )


@app.post("/courses")
async def create_course(request: Request, course: CourseCreate) -> JSONResponse:
    duplicated_course = next(
        (
            item
            for item in courses_db
            if item["course_name"].strip().lower() == course.course_name.strip().lower()
        ),
        None,
    )
    if duplicated_course:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Lỗi: Tên khóa học này đã tồn tại trong danh mục đào tạo!",
                "error": "ERR-EDU-01: Course name duplicates an existing record in memory array.",
            },
        )

    new_course = {
        "id": max((course_item["id"] for course_item in courses_db), default=0) + 1,
        "course_name": course.course_name.strip(),
        "duration_hours": course.duration_hours,
        "price": course.price,
        "status": "active",
        "created_at": utc_timestamp(),
    }
    courses_db.append(new_course)

    return json_api_response(
        request=request,
        status_code=status.HTTP_201_CREATED,
        message="Tạo mới khóa học thành công!",
        data=new_course,
    )


@app.delete("/courses/{course_id}")
async def delete_course(request: Request, course_id: int) -> JSONResponse:
    course_index = next(
        (index for index, course in enumerate(courses_db) if course["id"] == course_id),
        None,
    )
    if course_index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": "Lỗi: Không tìm thấy mã khóa học yêu cầu để xóa!",
                "error": "ERR-EDU-02: Target course ID can not be found.",
            },
        )

    courses_db.pop(course_index)
    return json_api_response(
        request=request,
        status_code=status.HTTP_200_OK,
        message="Xóa khóa học thành công!",
    )

