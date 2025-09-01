"""
Test configuration and fixtures for VKarma API tests
"""
import asyncio
import os
import pytest
import pytest_asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from testcontainers.postgres import PostgresContainer
from testcontainers.redis import RedisContainer

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.models import User, Organization
from main import create_app

# Set test environment
os.environ["ENVIRONMENT"] = "testing"

settings = get_settings()


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def postgres_container():
    """Start PostgreSQL container for testing"""
    with PostgresContainer("postgres:15", driver="asyncpg") as postgres:
        # Override database URL for tests
        os.environ["DATABASE_URL"] = postgres.get_connection_url()
        yield postgres


@pytest.fixture(scope="session")
async def redis_container():
    """Start Redis container for testing"""
    with RedisContainer("redis:7-alpine") as redis:
        # Override Redis URL for tests
        os.environ["REDIS_URL"] = redis.get_connection_url()
        yield redis


@pytest.fixture(scope="session")
async def test_engine(postgres_container):
    """Create test database engine"""
    engine = create_async_engine(
        postgres_container.get_connection_url(),
        echo=False,
        pool_pre_ping=True,
    )
    
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # Clean up
    await engine.dispose()


@pytest.fixture(scope="function")
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test"""
    async_session = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def app(db_session):
    """Create FastAPI app instance for testing"""
    app = create_app()
    
    # Override database dependency
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    yield app
    
    # Clean up overrides
    app.dependency_overrides.clear()


@pytest.fixture
async def client(app) -> AsyncGenerator[AsyncClient, None]:
    """Create HTTP client for testing"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def test_organization(db_session: AsyncSession) -> Organization:
    """Create a test organization"""
    org = Organization(
        name="Test Organization",
        plan="free",
        settings={"theme": "light"}
    )
    db_session.add(org)
    await db_session.commit()
    await db_session.refresh(org)
    return org


@pytest.fixture
async def test_user(db_session: AsyncSession, test_organization: Organization) -> User:
    """Create a test user"""
    user = User(
        email="test@example.com",
        hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeSeEYEKpBYt5LUPy",  # "testpass123"
        name="Test User",
        is_active=True,
        organization_id=test_organization.id,
        role="owner"
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def auth_headers(test_user: User) -> dict:
    """Create authentication headers for test user"""
    from app.core.auth import create_access_token
    
    token = create_access_token({"sub": test_user.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def admin_user(db_session: AsyncSession, test_organization: Organization) -> User:
    """Create a test admin user"""
    user = User(
        email="admin@example.com",
        hashed_password="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LeSeEYEKpBYt5LUPy",
        name="Admin User",
        is_active=True,
        organization_id=test_organization.id,
        role="admin"
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def admin_headers(admin_user: User) -> dict:
    """Create authentication headers for admin user"""
    from app.core.auth import create_access_token
    
    token = create_access_token({"sub": admin_user.email})
    return {"Authorization": f"Bearer {token}"}


# Mock fixtures for external services
@pytest.fixture
def mock_openai(mocker):
    """Mock OpenAI API calls"""
    mock_response = mocker.MagicMock()
    mock_response.choices = [
        mocker.MagicMock(message=mocker.MagicMock(content="Generated content"))
    ]
    return mocker.patch("openai.AsyncOpenAI.chat.completions.create", return_value=mock_response)


@pytest.fixture
def mock_stripe(mocker):
    """Mock Stripe API calls"""
    return {
        "customer": mocker.patch("stripe.Customer"),
        "subscription": mocker.patch("stripe.Subscription"),
        "invoice": mocker.patch("stripe.Invoice"),
        "checkout_session": mocker.patch("stripe.checkout.Session"),
    }


@pytest.fixture
def mock_redis(mocker):
    """Mock Redis operations"""
    mock_redis = mocker.MagicMock()
    return mocker.patch("redis.Redis.from_url", return_value=mock_redis)


@pytest.fixture
def mock_file_storage(mocker):
    """Mock file storage operations"""
    return mocker.patch("app.services.file_storage.FileStorageService")