"""
账号管理 API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

from ..database import get_db
from ..models.account import Account, AccountStatus
from ..services.auth_service import auth_service

router = APIRouter()


# --- Schema ---

class AccountCreate(BaseModel):
    phone: str = Field(..., description="手机号", min_length=11, max_length=11)
    password: str = Field(..., description="密码")
    patient_name: Optional[str] = Field(None, description="患者姓名")
    patient_id_card: Optional[str] = Field(None, description="患者身份证号")


class AccountUpdate(BaseModel):
    password: Optional[str] = None
    patient_name: Optional[str] = None
    patient_id_card: Optional[str] = None


class AccountResponse(BaseModel):
    id: int
    phone: str
    patient_name: Optional[str]
    patient_id_card: Optional[str]
    status: AccountStatus
    session_expire_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Routes ---

@router.post("", response_model=AccountResponse, status_code=201)
async def create_account(data: AccountCreate, db: AsyncSession = Depends(get_db)):
    """添加新账号"""
    # 检查手机号是否已存在
    result = await db.execute(select(Account).where(Account.phone == data.phone))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该手机号已存在")

    account = Account(
        phone=data.phone,
        password_encrypted=auth_service.encrypt_password(data.password),
        patient_name=data.patient_name,
        patient_id_card=data.patient_id_card,
        status=AccountStatus.INACTIVE,
    )
    db.add(account)
    await db.flush()
    await db.refresh(account)
    return account


@router.get("", response_model=List[AccountResponse])
async def list_accounts(
    status: Optional[AccountStatus] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取账号列表"""
    query = select(Account)
    if status:
        query = query.where(Account.status == status)
    query = query.order_by(Account.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(account_id: int, db: AsyncSession = Depends(get_db)):
    """获取单个账号详情"""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")
    return account


@router.put("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: int,
    data: AccountUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新账号信息"""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")

    if data.password is not None:
        account.password_encrypted = auth_service.encrypt_password(data.password)
    if data.patient_name is not None:
        account.patient_name = data.patient_name
    if data.patient_id_card is not None:
        account.patient_id_card = data.patient_id_card

    await db.flush()
    await db.refresh(account)
    return account


@router.delete("/{account_id}")
async def delete_account(account_id: int, db: AsyncSession = Depends(get_db)):
    """删除账号"""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")
    await db.delete(account)
    return {"detail": "账号已删除"}


@router.post("/{account_id}/verify")
async def verify_account(account_id: int, db: AsyncSession = Depends(get_db)):
    """触发账号登录验证"""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")

    # 异步启动登录流程
    try:
        result_data = await auth_service.login(account, db)
        return {"detail": "登录成功", "data": result_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"登录失败: {str(e)}")


@router.post("/{account_id}/logout")
async def logout_account(account_id: int, db: AsyncSession = Depends(get_db)):
    """登出账号"""
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="账号不存在")

    account.cookies_json = None
    account.token = None
    account.session_expire_at = None
    account.status = AccountStatus.INACTIVE
    await db.flush()
    return {"detail": "已登出"}
