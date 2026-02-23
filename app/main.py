

from sqlalchemy import tuple_
from sqlmodel import col, func, select, or_

from app.config.database import get_db
from fastapi import Depends, FastAPI, HTTPException, Response, status
from sqlalchemy.orm import Session
from app.dtos.post_dto import CreatePostRequest, PostResponse
from app.dtos.shared import ApiPageResponse, ApiResponse, PageResponse, RequestParameters
from app.dtos.user_dto import CreateUserRequest
from app.models.post import Post
from app.models.user import User

app = FastAPI()


@app.get("/posts", response_model=ApiPageResponse[PostResponse])
def get_posts(
    req: RequestParameters = Depends(),
    db: Session = Depends(get_db)
):
    skip: int = (req.pageNumber - 1) * req.pageSize

    filters: list = []

    if req.search:
        term = f"%{req.search}%"
        filters.append(
            or_(
                Post.title.ilike(term),
                Post.content.ilike(term)
            )
        )

    # ---- Total Count (respect filters) ----
    count_stmt = select(func.count()).select_from(Post)

    if filters:
        count_stmt = count_stmt.where(*filters)

    total_count: int | None = db.scalar(count_stmt)

    total_pages = (total_count + req.pageSize - 1) // req.pageSize

    # ---- Data Query ----
    stmt = (
        select(Post.id, Post.title, Post.content, Post.published,
               Post.createdAt).order_by(col(Post.createdAt).desc()).offset(skip)
        .limit(req.pageSize)
    )

    if filters:
        stmt = stmt.where(*filters)

    result = db.execute(stmt).all()

    posts = [
        PostResponse(
            id=p.id,
            title=p.title,
            content=p.content,
            published=p.published,
            created_at=p.createdAt
        )
        for p in result
    ]

    paged_response = PageResponse[PostResponse](
        pageNumber=req.pageNumber,
        pageSize=req.pageSize,
        totalCount=total_count,
        totalPages=total_pages,
        records=posts
    )

    return ApiPageResponse[PostResponse](
        message="Successful",
        isSuccessful=True,
        statusCode=status.HTTP_200_OK,
        data=paged_response
    )


@app.post('/posts', status_code=status.HTTP_201_CREATED, response_model=ApiResponse[PostResponse])
def create_post(post: CreatePostRequest, db: Session = Depends(get_db)):
    postExist = db.query(Post).filter(
        Post.content == post.content, Post.title == post.title).count()
    if (postExist > 0):
        return {"message": "This post already exist"}

    new_post: Post = Post(
        title=post.title, content=post.content, published=post.published)
    db.add(new_post)
    db.commit()
    db.refresh(new_post)

    return ApiResponse[PostResponse](
        message="Successful",
        isSuccessful=True,
        statusCode=status.HTTP_201_CREATED,
        data=new_post
    )


@app.post('/posts/bulk', status_code=status.HTTP_201_CREATED, response_model=ApiResponse[list[PostResponse]])
def create_posts(posts: list[CreatePostRequest], db: Session = Depends(get_db)):

    if not posts:
        return ApiResponse[list[PostResponse]](
            message="No posts supplied",
            isSuccessful=True,
            statusCode=status.HTTP_400_BAD_REQUEST,
            data=None
        )
    # Build uniqueness keys
    keys = {(p.title, p.content) for p in posts}

    # Single query to fetch existing records
    existing = db.query(Post.title, Post.content).filter(
        tuple_(Post.title, Post.content).in_(keys)
    ).all()

    existing_keys = set(existing)

    # Filter only new posts
    new_posts = [
        Post(title=p.title, content=p.content, published=p.published)
        for p in posts
        if (p.title, p.content) not in existing_keys
    ]

    if not new_posts:
        return ApiResponse[list[PostResponse]](
            message="All posts already exist",
            isSuccessful=True,
            statusCode=status.HTTP_409_CONFLICT,
            data=None
        )

    db.add_all(new_posts)
    db.commit()

    for post in new_posts:
        db.refresh(post)

    selected_posts = [
        PostResponse(
            id=p.id,
            title=p.title,
            content=p.content,
            published=p.published,
            created_at=p.createdAt
        )
        for p in new_posts
    ]

    return ApiResponse[list[PostResponse]](
        message="Successful",
        isSuccessful=True,
        statusCode=status.HTTP_201_CREATED,
        data=selected_posts
    )


@app.get("/posts/{id}")
def get_post(id: int, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.id == id).first()
    if (post == None):
        return {"message": "Post not found"}
    return {"data": post}


@app.delete("/posts/{id}")
def delete_post(id: int, db: Session = Depends(get_db)):
    post_query = db.query(Post).filter(Post.id == id)
    if (post_query.count() <= 0):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"post with id: {id} was not found")

    post_query.delete(synchronize_session=False)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.put("/posts/{id}")
def update_post(id: int, model: CreatePostRequest, db: Session = Depends(get_db)):
    post_query = db.query(Post).filter(Post.id == id)

    post = post_query.first()
    if (post == None):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"post with id: {id} was not found")

    post_query.update(model.model_dump(), synchronize_session=False)
    db.commit()
    return Response(status_code=status.HTTP_200_OK)


@app.post("/users", response_model=ApiResponse)
def create_user(model: CreateUserRequest, db: Session = Depends(get_db)):
    userExist = db.query(User).filter(User.email == model.email).first()
    if (userExist):
        return ApiResponse(
            message="Account already exist. Login instead",
            isSuccessful=False,
            statusCode=status.HTTP_409_CONFLICT
        )

    new_user = User(name=model.username, email=model.email,
                    password=model.password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return ApiResponse(
        message="User created successfully",
        isSuccessful=True,
        statusCode=status.HTTP_201_CREATED
    )
