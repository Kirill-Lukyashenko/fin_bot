from aiogram import F, Router
from aiogram.types import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from utils.telegram_helper import get_active_user

from obligation import ObligationType

from obligation_repository import ObligationRepository

from keyboards import (
    main_keyboard,
    obligations_keyboard
)

router = Router()

obligation_repository = ObligationRepository()

@router.message(F.text == "📝 Обязательства")
async def obligations_handler(message : Message, state : FSMContext):

    await state.clear()

    await message.answer(
        "Управление обязательствами",
        reply_markup= obligations_keyboard
    )

@router.message(F.text == "Главное меню")
async def return_to_main_handler(message : Message, state : FSMContext):

    await state.clear()

    await message.answer(
        "Возврат в главное меню",
        reply_markup= main_keyboard
    )

@router.message(F.text == "📙 Список обязательств")
async def obligation_list(message: Message, state : FSMContext):

    await state.clear()

    user = await get_active_user(message, main_keyboard)

    if user is None:

        return

    obligations = obligation_repository.get_obligations_by_user_id(user_id= user.user_id)

    message_text = ""

    if not obligations:

        await message.answer("Обязательств нет")

        return

    for obligation in obligations:

        if obligation.obligation_type == ObligationType.DEBT:

            message_text = message_text + "Долг:\n"

        elif obligation.obligation_type == ObligationType.LOAN:

            message_text = message_text + "Займ:\n"


