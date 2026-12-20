from aiogram import F, Router
from aiogram.types import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from utils.telegram_helper import get_active_user

from obligation import ObligationType

from obligation_repository import ObligationRepository
from user_repository import UserRepository

from keyboards import (
    main_keyboard,
    obligations_keyboard,
    obligation_type_keyboard
)

router = Router()

obligation_repository = ObligationRepository()
user_repository = UserRepository()

class RegisterObligationState(StatesGroup):

    obligation_type = State()
    counterparty = State()
    amount = State()
    remaining_amount = State()
    currency = State()
    start_date = State()
    end_date = State()
    comment = State()
    confirmation = State()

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

    if not obligations:

        await message.answer("Обязательств нет")

        return

    debt_text = ""
    loan_text = ""                                                                                                                                                                                                                           

    for obligation in obligations:

        amount = f"{obligation.amount:,.2f}".replace(",", " ")

        remaining_amount = f"{obligation.remaining_amount:,.2f}".replace(",", " ")

        repaid_amount = f"{obligation.amount - obligation.remaining_amount:,.2f}".replace(",", " ")

        start_date = obligation.start_date.strftime("%d.%m.%Y")

        end_date = (
            obligation.end_date.strftime("%d.%m.%Y")
            if obligation.end_date is not None
            else "Не установлена"
        )

        repayment_percent = (
            (obligation.amount - obligation.remaining_amount) / obligation.amount
        ) * 100

        if obligation.obligation_type == ObligationType.DEBT:

            debt_text += (
                "🔴 ДОЛГ\n\n"
                f"Контрагент: {obligation.counterparty}\n"
                f"Первоначальная сумма: {amount} {obligation.currency.value}\n"
                f"Остаток долга: {remaining_amount} {obligation.currency.value}\n"
                f"Погашено: {repaid_amount} {obligation.currency.value}\n"
                f"Дата получения: {start_date}\n"
                f"Дата возврата: {end_date}\n"
                f"Цель получения: {obligation.comment}\n\n"
                f"Прогресс погашения: {repayment_percent:.1f} %\n"
                "___________________\n\n"
            )

        elif obligation.obligation_type == ObligationType.LOAN:

            loan_text += (
                "🟢 ЗАЙМ\n\n"
                f"Контрагент: {obligation.counterparty}\n"
                f"Первоначальная сумма: {amount} {obligation.currency.value}\n"
                f"Остаток займа: {remaining_amount} {obligation.currency.value}\n"
                f"Возвращено: {repaid_amount} {obligation.currency.value}\n"
                f"Дата выдачи: {start_date}\n"
                f"Дата возврата: {end_date}\n"
                f"Цель выдачи: {obligation.comment}\n\n"
                f"Прогресс возврата: {repayment_percent:.1f} %\n"
                "___________________\n\n"
            )

    message_text = (
        "Список ваших обязательств\n\n"
        f"{debt_text}"
        f"{loan_text}"
    )

    await message.answer(message_text,
                         reply_markup= obligations_keyboard)

@router.message(F.text =="➕Добавить существующее")
async def register_obligation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, main_keyboard)

    if user is None:
        return

    await state.clear()

    await state.set_state(RegisterObligationState.obligation_type)

    await message.answer(
        "Выберите тип существующего обязательства\n",
        reply_markup= obligation_type_keyboard
    )



