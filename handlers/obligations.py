from aiogram import F, Router
from aiogram.types import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
import sqlite3
from decimal import Decimal, InvalidOperation
from datetime import datetime, date

from utils.telegram_helper import get_active_user
from utils.validation import validate_amount

from obligation import Obligation, ObligationType, CurrencyType
from obligation_service import ObligationService
from obligation_repository import ObligationRepository
from transaction_repository import TransactionRepository
from account_repository import AccountRepository

from keyboards import (
    main_keyboard,
    obligations_keyboard,
    obligation_type_keyboard,
    fsm_navigation_keyboard,
    currency_select_keyboard,
    fsm_option_keyboard,
    obligation_confirm_keyboard,
    accounts_select_keyboard,
    repay_obligation_type_keyboard,
    obligations_select_keyboard
)

router = Router()

obligation_repository = ObligationRepository()
transaction_repository = TransactionRepository()
account_repository = AccountRepository()

obligation_service = ObligationService(
    obligation_repository = obligation_repository,
    transaction_repository = transaction_repository,
    account_repository = account_repository
)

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

class CreateObligationState(StatesGroup):

    counterparty = State()
    amount = State()
    currency = State()
    account = State()
    start_date = State()
    end_date = State()
    comment = State()
    confirmation = State()

class RepayObligationState(StatesGroup):

    obligation_type = State()
    obligation = State()
    amount = State()
    account = State()
    repayment_date = State()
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

@router.message(StateFilter(None), F.text == "📙 Список обязательств")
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
                "_________________________________________\n\n"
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
                "_________________________________________\n\n"
            )

    message_text = (
        "Список ваших обязательств\n\n"
        f"{debt_text}"
        f"{loan_text}"
    )

    await message.answer(message_text,
                         reply_markup= obligations_keyboard)

@router.message(StateFilter(None), F.text =="📨Добавить существующее")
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

@router.message(StateFilter(None),F.text.in_({"📥 Долг","📤 Займ"}))
async def add_new_obligation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, main_keyboard)

    if user is None:
        return

    await state.clear()

    if message.text == "📥 Долг":

        obligation_type = ObligationType.DEBT.value

    elif message.text == "📤 Займ":

        obligation_type = ObligationType.LOAN.value

    await state.update_data(obligation_type = obligation_type)

    await state.set_state(CreateObligationState.counterparty)

    await message.answer(
        "Введите контрагента\n",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(StateFilter(None), F.text == "💸Погасить обязательство")
async def repay_obligation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    await state.clear()

    await state.set_state(RepayObligationState.obligation_type)

    await message.answer(
        "Выберите тип обязательства\n",
        reply_markup= repay_obligation_type_keyboard
    )
    
@router.message(StateFilter(RegisterObligationState), F.text == "❌ Отмена")
async def register_obligation_cancel(message : Message, state : FSMContext) -> None:

    await state.clear()

    await message.answer(
        "Отмена регистрации существующего обязательства",
        reply_markup= obligations_keyboard
    )

@router.message(StateFilter(CreateObligationState), F.text == "❌ Отмена")
async def add_new_obligation_cancel(message : Message, state : FSMContext) -> None:

    await state.clear()

    await message.answer(
        "Отмена добавления нового обязательства\n",
        reply_markup= obligations_keyboard
    )

@router.message(StateFilter(RepayObligationState),F.text == "❌ Отмена")
async def repay_obligation_cancel(message : Message, state : FSMContext) -> None:

    await state.clear()

    await message.answer(
        "Отмена полного или частичного погашения обязательства\n",
        reply_markup= obligations_keyboard
    )

@router.message(StateFilter(CreateObligationState), F.text == "⬅️ Назад")
async def add_new_obligation_back(message : Message, state : FSMContext) -> None:

    current_state = await state.get_state()

    if current_state == CreateObligationState.counterparty.state:

        await state.clear()

        await message.answer(
            "Отмена добавления нового обязательства\n",
            reply_markup= obligations_keyboard
        )

    elif current_state == CreateObligationState.amount.state:

        await state.set_state(CreateObligationState.counterparty)

        await message.answer(
            "Введите контрагента\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == CreateObligationState.currency.state:

        await state.set_state(CreateObligationState.amount)

        await message.answer(
            "Введите начальную сумму обязательства\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == CreateObligationState.account.state:

        await state.set_state(CreateObligationState.currency)

        await message.answer(
            "Выберите валюту обязательства\n",
            reply_markup= currency_select_keyboard()
        )

    elif current_state == CreateObligationState.start_date.state:

        user = await get_active_user(message, main_keyboard)

        if user is None:

            return

        account_list = account_repository.get_active_accounts(user_id= user.user_id)

        accounts = []

        data = await state.get_data()

        currency = data["currency"]

        for account in account_list:

            if account.currency == currency:

                accounts.append(account)

        if not accounts:

            await state.set_state(CreateObligationState.currency)

            await message.answer(
                f"У вас нет активных счетов в валюте {currency}\n",
                reply_markup= currency_select_keyboard()
            )

            return

        await state.set_state(CreateObligationState.account)

        await message.answer(
            "Выберите счёт для обязательства\n",
            reply_markup= accounts_select_keyboard(accounts)
        )

    elif current_state == CreateObligationState.end_date.state:

        await state.set_state(CreateObligationState.start_date)

        await message.answer(
            "Введите дату начала обязательства в формате ДД.ММ.ГГГГ\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == CreateObligationState.comment.state:

        await state.set_state(CreateObligationState.end_date)

        await message.answer(
            "Введите дату окончания обязательства если она есть",
            reply_markup= fsm_option_keyboard
        )

    elif current_state == CreateObligationState.confirmation.state:

        await state.set_state(CreateObligationState.comment)

        await message.answer(
            "Введите назначение обязательства\n",
            reply_markup= fsm_option_keyboard
        )

@router.message(StateFilter(RegisterObligationState), F.text == "⬅️ Назад")
async def register_obligation_back(message : Message, state : FSMContext) -> None:

    current_state = await state.get_state()

    if current_state == RegisterObligationState.obligation_type.state:

        await state.clear()

        await message.answer(
            "Отмена регистрации существующего обязательства",
            reply_markup= obligations_keyboard
        )

        return

    elif current_state == RegisterObligationState.counterparty.state:

        await state.set_state(RegisterObligationState.obligation_type)

        await message.answer(
            "Выберите тип существующего обязательства\n",
            reply_markup= obligation_type_keyboard
        )

    elif current_state == RegisterObligationState.amount.state:

        await state.set_state(RegisterObligationState.counterparty)

        await message.answer(
            "Введите контрагента\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == RegisterObligationState.remaining_amount.state:

        await state.set_state(RegisterObligationState.amount)

        await message.answer(
            "Введите начальную сумму обязательства\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == RegisterObligationState.currency.state:

        await state.set_state(RegisterObligationState.remaining_amount)

        await message.answer(
            "Введите оставшуюся сумму обязательства\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == RegisterObligationState.start_date.state:

        await state.set_state(RegisterObligationState.currency)

        await message.answer(
            "Введите валюту обязательства\n",
            reply_markup= currency_select_keyboard()
        )

    elif current_state == RegisterObligationState.end_date.state:

        await state.set_state(RegisterObligationState.start_date)

        await message.answer(
            "Введите дату начала обязательства\n",
            reply_markup= fsm_navigation_keyboard
        )

    elif current_state == RegisterObligationState.comment.state:

        await state.set_state(RegisterObligationState.end_date)

        await message.answer(
            "Введите дату окончания обязательства",
            reply_markup= fsm_option_keyboard
        )

    elif current_state == RegisterObligationState.confirmation.state:

        await state.set_state(RegisterObligationState.comment)

        await message.answer(
            "Введите цель обязательства",
            reply_markup= fsm_option_keyboard
        )

@router.message(StateFilter(RepayObligationState), F.text == "⬅️ Назад")
async def repay_obligation_back(message : Message, state : FSMContext) -> None:

    current_state = await state.get_state()

    

# Блок обработчиков для функции регистрации существующего обязательства
# В результате получаем объект Obligtions который после передаем для сохранения обязательства в базе
# Регистрация существующего обязательства не меняет баланс существующего счета

@router.message(StateFilter(RegisterObligationState.obligation_type), F.text.in_({"📥 Долг","📤 Займ"}))
async def register_obligation_type(message : Message, state : FSMContext) -> None:


    if message.text == "📥 Долг":

        await state.update_data(obligation_type = ObligationType.DEBT.value)

    elif message.text == "📤 Займ":

        await state.update_data(obligation_type = ObligationType.LOAN.value)

    await state.set_state(RegisterObligationState.counterparty)

    await message.answer(
        "Введите контрагента\n",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(RegisterObligationState.counterparty)
async def register_obligation_counterparty(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите контрагента текстом\n")

        return

    counterparty = message.text.strip()

    if not counterparty:

        await message.answer("Контрагент не может быть пустым\n")

        return

    await state.update_data(counterparty = counterparty)

    await state.set_state(RegisterObligationState.amount)

    await message.answer(
        "Введите начальную сумму обязательства",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(RegisterObligationState.amount)
async def register_obligation_amount(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите начальную сумму обязательства\n")

        return   

    amount = message.text.strip()

    if not amount:

        await message.answer("Первоначальная сумма не может быть пустой\n")

        return

    try:

        amount = validate_amount(amount)

    except (ValueError, TypeError) as error:

        await message.answer(str(error))

        return

    await state.update_data(amount = str(amount))

    await state.set_state(RegisterObligationState.remaining_amount)

    await message.answer(
        "Введите оставшуюся сумму обязательства\n",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(RegisterObligationState.remaining_amount)
async def register_obligation_remaining_amount(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите оставшуюся сумму обязательства\n")

        return   

    remaining_amount = message.text.strip()

    if not remaining_amount:

        await message.answer("Оставшаяся сумма не может быть пустой\n")

        return

    try:

        remaining_amount = validate_amount(remaining_amount)

    except (ValueError, TypeError) as error:

        await message.answer(str(error))

        return

    data = await state.get_data()

    if remaining_amount > Decimal(data["amount"]):

        await message.answer("Оставшаяся сумма не может быть больше начальной суммы обязательства\n")

        return

    await state.update_data(remaining_amount = str(remaining_amount))

    await state.set_state(RegisterObligationState.currency)

    await message.answer(
        "Выберите валюту обязательства\n",
        reply_markup= currency_select_keyboard()
    )

@router.message(RegisterObligationState.currency)
async def register_obligation_currency(message : Message, state : FSMContext) -> None:

    if message.text is None:
    
        await message.answer("Введите валюту обязательства\n")
    
        return

    currency = message.text.strip().upper()

    if not currency:
        
        await message.answer("Валюта не может быть пустой\n")

        return  

    if currency not in CurrencyType:

        await message.answer("Введнной валюты не сущетсвует в базе")

        return

    await state.update_data(currency = currency)

    await state.set_state(RegisterObligationState.start_date)

    await message.answer(
        "Введите дату начала обязательства в формате ДД.ММ.ГГГГ",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(RegisterObligationState.start_date)
async def register_obligation_start_date(message : Message, state : FSMContext) -> None:
    
    if message.text is None:
    
        await message.answer("Введите дату начала обязательства\n")
    
        return

    start_date = message.text.strip()

    if not start_date:
        
        await message.answer("Дата не может быть пустой\n")

        return 

    try:

        start_date = datetime.strptime(start_date, "%d.%m.%Y").date()

    except ValueError:

        await message.answer("Введите дату в корректном формате ДД.ММ.ГГГГ\n")

        return

    if start_date > date.today():

        await message.answer("Дата начала обязательства не может быть в будущем")

        return

    await state.update_data(start_date = start_date.isoformat())

    await state.set_state(RegisterObligationState.end_date)

    await message.answer(
        "Введите дату окончания обязательства если она есть\n",
        reply_markup= fsm_option_keyboard
    )

@router.message(RegisterObligationState.end_date)
async def register_obligation_end_date(message : Message, state : FSMContext) -> None:
    
    if message.text is None:
    
        await message.answer("Введите дату окончания обязательства\n")
    
        return

    if message.text == "➡️ Пропустить":

        await state.update_data(end_date = None)

        await state.set_state(RegisterObligationState.comment)

        await message.answer(
            "Введите цель обязательства или комментарий\n",
            reply_markup= fsm_option_keyboard
        )

        return

    end_date = message.text.strip()

    if not end_date:
        
        await message.answer("Дата не может быть пустой\n")

        return 

    try:

        end_date = datetime.strptime(end_date, "%d.%m.%Y").date()

    except ValueError:

        await message.answer("Введите дату в корректном формате ДД.ММ.ГГГГ\n")

        return

    data = await state.get_data()

    start_date = date.fromisoformat(data["start_date"])

    if end_date < start_date:

        await message.answer("Дата окончания обязательства не может быть раньше даты начала\n")

        return

    await state.update_data(end_date = end_date.isoformat())

    await state.set_state(RegisterObligationState.comment)

    await message.answer(
        "Введите цель обязательства или комментарий\n",
        reply_markup= fsm_option_keyboard
    )


@router.message(RegisterObligationState.comment)
async def register_obligation_comment(message : Message, state : FSMContext) -> None:

    if message.text is None:
    
        await message.answer("Введите цель обязательства или комментарий\n")
    
        return

    comment = message.text.strip()

    if not comment:
        
        await message.answer("Комментарий не может быть пустым\n")

        return

    if message.text == "➡️ Пропустить":

        comment = ""

    await state.update_data(comment = comment)

    data = await state.get_data()

    obligation_type = data["obligation_type"]
    amount = Decimal(data["amount"])
    remaining_amount = Decimal(data["remaining_amount"])
    repaid_amount = amount - remaining_amount
    repayment_percent = (repaid_amount / amount) * 100
    start_date = date.fromisoformat(data["start_date"]).strftime("%d.%m.%Y")
    end_date = (
        date.fromisoformat(data["end_date"]).strftime("%d.%m.%Y") if data["end_date"] is not None
        else "Не установлена"
    )

    amount_text = f"{amount:,.2f}".replace(",", " ")
    remaining_amount_text = f"{remaining_amount:,.2f}".replace(",", " ")
    repaid_amount_text = f"{repaid_amount:,.2f}".replace(",", " ")
    comment_text = data["comment"] or "Не указан"

    await state.set_state(RegisterObligationState.confirmation)

    confirm_message = "Регистрация существующего обязательства\n\n"

    current_type = ""

    if obligation_type == ObligationType.DEBT.value:

        current_type = "🔴 ДОЛГ\n"

    elif obligation_type == ObligationType.LOAN.value:

        current_type = "🟢 ЗАЙМ\n"

    confirm_message += (
        f"{current_type}"
        f"Контрагент: {data["counterparty"]}\n"
        f"Первоначальная сумма: {amount_text} {data["currency"]}\n"
        f"Оставшаяся сумма: {remaining_amount_text} {data["currency"]}\n"
        f"Внесено: {repaid_amount_text} {data["currency"]}\n"
        f"Дата получения: {start_date}\n"
        f"Дата возврата: {end_date}\n"
        f"Цель получения: {comment_text}\n\n"
        f"Прогресс обязательства: {repayment_percent:.1f} %\n\n"
        "Проверьте введённые данные\n"
        "Регистрация обязательства не изменит баланс ваших счетов\n"
    )

    await message.answer(
        confirm_message,
        reply_markup= obligation_confirm_keyboard
    )

@router.message(RegisterObligationState.confirmation, F.text == "✅ Подтвердить обязательство")
async def register_obligation_confirmation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, main_keyboard)

    if user is None:

        return

    data = await state.get_data()

    try:

        end_date = (
            date.fromisoformat(data["end_date"])
            if data["end_date"] is not None
            else None
        )
        
        obligation = Obligation(
            obligation_id= None,
            user_id= user.user_id,
            obligation_type= ObligationType(data["obligation_type"]),
            counterparty= data["counterparty"],
            amount= Decimal(data["amount"]),
            remaining_amount = Decimal(data["remaining_amount"]),
            currency = CurrencyType(data["currency"]),
            start_date = date.fromisoformat(data["start_date"]),
            end_date = end_date,
            comment = data["comment"],
            is_active = True
        )

        obligation_service.register_existing_obligation(obligation= obligation, user_id= user.user_id)

    except (ValueError, TypeError, InvalidOperation) as error:

        await message.answer(
            f"Ошибка регистрации обязательства:\n{error}"
        )

        return
    
    except KeyError:

        await state.clear()

        await message.answer(
            "Данные регистрации неполные. Начните регистрацию заново.",
            reply_markup = obligations_keyboard
        )

        return

    except sqlite3.Error:

        await message.answer(
            "Ошибка базы данных. Попробуйте повторить операцию."
        )

        return

    await state.clear()

    await message.answer(
        "Обязательство успешно зарегистрировано",
        reply_markup = obligations_keyboard
    )

# Блок обработчиков для функции добавления нового обязательства
# В результате получаем объект Obligtions который после передаем для сохранения обязательства в базе
# Добавление нового обязательства  меняет баланс существующего счета

@router.message(CreateObligationState.counterparty)
async def add_obligation_counterparty(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите контрагента текстом\n")

        return

    counterparty = message.text.strip()

    if not counterparty:

        await message.answer("Контрагент не может быть пустым\n")

        return

    await state.update_data(counterparty= counterparty)

    await state.set_state(CreateObligationState.amount)

    await message.answer(
        "Введите начальную сумму обязательства\n",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(CreateObligationState.amount)
async def add_obligation_amount(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите начальную сумму обязательства\n")

        return

    amount = message.text.strip()

    if not amount:

        await message.answer("Начальная сумма обязательства не может быть пустой\n")

        return

    try:

        amount = validate_amount(amount)

    except (ValueError, TypeError) as error:

        await message.answer(str(error))

        return

    await state.update_data(amount = str(amount))

    await state.set_state(CreateObligationState.currency)

    await message.answer(
            "Выберите валюту обязательства\n",
            reply_markup= currency_select_keyboard()
        )

@router.message(CreateObligationState.currency)
async def add_obligation_currency(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Выберите валюту обязательства\n")

        return

    currency = message.text.strip().upper()

    if not currency:

        await message.answer("Валюта обязательства не может быть пустой\n")

        return

    if currency not in CurrencyType:

        await message.answer("Введённая валюта не поддерживается\n")

        return

    user = await get_active_user(message, main_keyboard)

    if user is None:

        return

    account_list = account_repository.get_active_accounts(user_id= user.user_id)

    accounts = []

    for account in account_list:

        if account.currency == currency:

            accounts.append(account)

    if not accounts:

        await message.answer(
            f"У вас нет активных счетов в валюте {currency}\n",
            reply_markup= currency_select_keyboard()
        )

        return

    await state.update_data(currency = currency)

    await state.set_state(CreateObligationState.account)

    await message.answer(
        "Выберите счёт для исполнения обязательства\n",
        reply_markup= accounts_select_keyboard(accounts)
    )

@router.message(CreateObligationState.account)
async def add_obligation_account(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Выберите счёт для исполнения обязательства\n")

        return

    account_name = message.text.strip()

    if not account_name:

        await message.answer("Счёт обязательства не может быть пустым\n")

        return

    user = await get_active_user(message, main_keyboard)

    if user is None:
        return

    accounts = account_repository.get_active_accounts(user_id= user.user_id)

    selected_accounts = []

    data = await state.get_data()
    
    currency = data["currency"]

    for account in accounts:

        if account.currency != currency:

            continue

        if account.product_name is not None:

            button_text = f"{account.source}\n{account.product_name}"

        else:

            button_text = account.source

        if button_text == account_name:

            selected_accounts.append(account.object_number)


    if len(selected_accounts) == 0:

        await message.answer("Выбранный счёт не найден\n")

        return

    elif len(selected_accounts) == 1:

        account_id = selected_accounts[0]

        amount = Decimal(data["amount"])
        obligation_type = data["obligation_type"]

        selected_account = account_repository.get_account_by_id(account_id, user.user_id)

        if selected_account is None:

            await message.answer("Выбранный счёт не найден\n")

            return

        if not selected_account.is_active:

            await message.answer("Выбранный счёт не активен\n")

            return

        if selected_account.currency != currency:

            await message.answer("Валюта выбранного счёта не соответствует валюте обязательства\n")

            return

        if obligation_type == ObligationType.LOAN.value:

            if selected_account.balance < amount:

                await message.answer(
                    "Недостаточно средств на выбранном счёте.\n"
                    f"Доступно: {selected_account.balance:,.2f} {currency}\n"
                    f"Необходимо: {amount:,.2f} {currency}\n\n"
                    "Выберите другой счёт или вернитесь назад."
                )

                return

    elif len(selected_accounts) >= 2:

        await message.answer(
                "Найдено несколько счетов с одинаковым названием.\n"
                "Невозможно однозначно определить счёт.",
        )

        return

    await state.update_data(account_id = account_id)

    await state.set_state(CreateObligationState.start_date)

    await message.answer(
        "Введите дату начала обязательства в формате ДД.ММ.ГГГГ\n",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(CreateObligationState.start_date)
async def add_obligation_start_date(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите дату начала обязательства в формате ДД.ММ.ГГГГ\n")

        return

    start_date = message.text.strip()

    if not start_date:

        await message.answer("Дата начала обязательства не может быть пустой")

        return

    try:

        start_date = datetime.strptime(start_date, "%d.%m.%Y").date()

    except ValueError:

        await message.answer("Введите дату в корректном формате ДД.ММ.ГГГГ\n")

        return

    if start_date > date.today():

        await message.answer("Дата начала обязательства не может быть в будущем")

        return

    await state.update_data(start_date = start_date.isoformat())

    await state.set_state(CreateObligationState.end_date)

    await message.answer(
        "Введите дату окончания обязательства если она есть\n",
        reply_markup= fsm_option_keyboard
    )


@router.message(CreateObligationState.end_date)
async def add_obligation_end_date(message : Message, state : FSMContext) -> None:
    
    if message.text is None:
    
        await message.answer("Введите дату окончания обязательства\n")
    
        return

    if message.text == "➡️ Пропустить":

        await state.update_data(end_date = None)

        await state.set_state(CreateObligationState.comment)

        await message.answer(
            "Введите цель обязательства или комментарий\n",
            reply_markup= fsm_option_keyboard
        )

        return

    end_date = message.text.strip()

    if not end_date:
        
        await message.answer("Дата не может быть пустой\n")

        return 

    try:

        end_date = datetime.strptime(end_date, "%d.%m.%Y").date()

    except ValueError:

        await message.answer("Введите дату в корректном формате ДД.ММ.ГГГГ\n")

        return

    data = await state.get_data()

    start_date = date.fromisoformat(data["start_date"])

    if end_date < start_date:

        await message.answer("Дата окончания обязательства не может быть раньше даты начала\n")

        return

    await state.update_data(end_date = end_date.isoformat())

    await state.set_state(CreateObligationState.comment)

    await message.answer(
        "Введите цель обязательства или комментарий\n",
        reply_markup= fsm_option_keyboard
    )

@router.message(CreateObligationState.comment)
async def add_obligation_comment(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Введите цель обязательства или комментарий\n")

        return

    comment = message.text.strip()

    if not comment:

        await message.answer("Комментарий не может быть пустым\n")

        return

    if message.text == "➡️ Пропустить":

        comment = ""

    await state.update_data(comment = comment)

    data = await state.get_data()

    obligation_type = data["obligation_type"]
    counterparty = data["counterparty"]
    amount = Decimal(data["amount"])
    currency = data["currency"]
    account_id = data["account_id"]
    start_date = date.fromisoformat(data["start_date"]).strftime("%d.%m.%Y")
    end_date = (
        date.fromisoformat(data["end_date"]).strftime("%d.%m.%Y")
        if data["end_date"] is not None
        else "Не установлена"
    )
    comment_text = data["comment"] or "Не указан"

    user = await get_active_user(message, main_keyboard)

    if user is None:
        return

    account = account_repository.get_account_by_id(account_id= account_id, user_id= user.user_id)

    if account is None:

        await message.answer("Выбранный счёт не найден\n")

        return

    if not account.is_active:

        await message.answer("Выбранный счёт не активен\n")

        return

    if account.currency != currency:

        await message.answer("Валюта выбранного счёта не соответсвует валюте обязательства\n")

        return

    account_name = (
        f"{account.source} - {account.product_name}"
        if account.product_name is not None
        else f"{account.source}"
    )

    current_balance = account.balance

    if obligation_type == ObligationType.DEBT.value:

        expected_balance = current_balance + amount

        obligation_type_text = "🔴 ДОЛГ"

    elif obligation_type == ObligationType.LOAN.value:

        if account.balance < amount:

            await state.set_state(CreateObligationState.amount)

            await message.answer(
                "Недостаточно средств на выбранном счёте.\n"
                f"Доступно: {current_balance:,.2f} {currency}\n"
                f"Необходимо: {amount:,.2f} {currency}\n\n"
                "Введите новую сумму обязательства\n",
                reply_markup=fsm_navigation_keyboard
            )

            return

        expected_balance = current_balance - amount

        obligation_type_text = "🟢 ЗАЙМ"

    else:

        await message.answer("Неизвестный тип обязательства\n")

        return

    amount_text = f"{amount:,.2f}".replace(","," ")
    expected_balance_text = f"{expected_balance:,.2f}".replace(","," ")
    current_balance_text = f"{current_balance:,.2f}".replace(","," ")

    message_text = "Создание нового обязательства:\n\n"

    message_text += (
        f"{obligation_type_text}\n\n"
        f"Контрагент: {counterparty}\n"
        f"Сумма: {amount_text} {currency}\n"
        f"Счёт: {account_name}\n"
        f"Дата начала: {start_date}\n"
        f"Дата возврата: {end_date}\n"
        f"Комментарий: {comment_text}\n\n"
        f"Изменение баланса:\n\n"
        f"Текущий баланс: {current_balance_text} {currency}\n"
        f"Ожидаемый баланс: {expected_balance_text} {currency}\n\n"
        f"Проверьте введенные данные перед подтверждением операции"
    )

    await state.set_state(CreateObligationState.confirmation)

    await message.answer(
        message_text,
        reply_markup= obligation_confirm_keyboard
    )

@router.message(CreateObligationState.confirmation, F.text == "✅ Подтвердить обязательство")
async def add_obligation_confirmation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, main_keyboard)

    if user is None:

        return

    data = await state.get_data()

    try:

        account_id = data["account_id"]

        account = account_repository.get_account_by_id(account_id= account_id, user_id= user.user_id)

        if account is None:
            raise ValueError("Выбранный счёт не найден")

        if not account.is_active:
            raise ValueError("Выбранный счёт не активен")

        if account.currency != data["currency"]:
            raise ValueError("Валюта счёта не соответствует валюте обязательства")

        end_date = (
            date.fromisoformat(data["end_date"])
            if data["end_date"] is not None
            else None
        )

        obligation = Obligation(
            obligation_id= None,
            user_id= user.user_id,
            obligation_type= ObligationType(data["obligation_type"]),
            counterparty= data["counterparty"],
            amount= Decimal(data["amount"]),
            remaining_amount= Decimal(data["amount"]),
            currency= CurrencyType(data["currency"]),
            start_date= date.fromisoformat(data["start_date"]),
            end_date= end_date,
            comment= data["comment"],
            is_active= True
        )

        obligation_service.create_obligation(obligation= obligation, account= account, user_id= user.user_id)

    except (InvalidOperation, ValueError, TypeError) as error:

        await message.answer(
            f"Ошибка регистрации обязательства:\n{error}"
        )

        return

    except KeyError:

        await state.clear()

        await message.answer(
            "Данные регистрации неполные. Начните регистрацию заново.",
            reply_markup = obligations_keyboard
        )

        return

    except sqlite3.Error:

        await message.answer(
            "Ошибка базы данных. Попробуйте повторить операцию."
        )

        return

    await state.clear()

    message_text = "Обязательство успешно добавлено\n\n"

    if obligation.obligation_type == ObligationType.DEBT:

        counterparty_text = f"{obligation.counterparty} выдал/а вам в долг"

    elif obligation.obligation_type == ObligationType.LOAN:

        counterparty_text = f"{obligation.counterparty} получил/а от вас займ"

    amount_text = f"{obligation.amount:,.2f}".replace(","," ")

    message_text += (
        f"{counterparty_text} {amount_text} {obligation.currency.value}"
    )

    await message.answer(
        message_text,
        reply_markup = obligations_keyboard
    )


# Блок обработчиков для функции частичного или полного погашения обязательства
# В результате деактивируется обязательство или меняется оставшаяся сумма, действие изменяет баланс счёта

@router.message(RepayObligationState.obligation_type)
async def repay_obligation_type(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    if message.text is None:

        await message.answer("Выберите тип обязательства\n")

        return

    message_by_user = message.text.strip()

    if not message_by_user:

        await message.answer("Тип обязательства не может быть пустым\n")

        return

    if message_by_user == "📥 Долг":

        obligation_type = ObligationType.DEBT

    elif message_by_user == "📤 Займ":

        obligation_type = ObligationType.LOAN

    else:

        await message.answer("Выберите корректный тип обязательства\n")

        return

    obligations = obligation_repository.get_obligations_by_user_id(user.user_id)

    obligations_by_type = []

    for obligation in obligations:

        if obligation.obligation_type == obligation_type:

            obligations_by_type.append(obligation)

    if not obligations_by_type:

        await message.answer(
            "У вас нет активных обязательств выбранного типа\n",
            reply_markup= repay_obligation_type_keyboard
        )

        return

    await state.update_data(obligation_type = obligation_type.value)

    await state.set_state(RepayObligationState.obligation)

    await message.answer(
        "Выберите обязательство для погашения\n",
        reply_markup= obligations_select_keyboard(obligations_by_type)
    )

@router.message(RepayObligationState.obligation)
async def obligation_repay_obligation(message: Message, state : FSMContext) -> None:

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    if message.text is None:

        await message.answer("Выберите ваше обязательство\n")

        return

    obligation_text = message.text.strip()

    if not obligation_text:

        await message.answer("Обязательство не может быть пустым\n")

        return

    try:

        obligation_id = int(obligation_text.split(" - ",1)[0].removeprefix("#"))

    except ValueError:

        await message.answer("Выберите корректное обязательство\n")

        return

    if obligation_id <= 0:

        await message.answer("Некорректный идентификатор обязательства\n")

        return

    obligation = obligation_repository.get_obligation_by_id(obligation_id, user.user_id)

    data = await state.get_data()

    if obligation is None:

        await message.answer("Обязательство не найдено\n")

        return

    if not obligation.is_active:

        await message.answer("Обязательство уже деактивировано\n")

        return

    if obligation.remaining_amount <= 0:

        await message.answer("Обязательство уже полностью погашено\n")

        return

    if obligation.obligation_type.value != data["obligation_type"]:

        await message.answer("Тип обязательства не соответствует выбранному\n")

        return

    await state.update_data(obligation_id = obligation_id)

    await state.set_state(RepayObligationState.amount)

    remaining_amount = f"{obligation.remaining_amount:,.2f}".replace(","," ")

    type_text = ""

    if obligation.obligation_type == ObligationType.DEBT:

        type_text = "Вы должны еще:"

    elif obligation.obligation_type == ObligationType.LOAN:

        type_text = "Вам должны еще:"

    answer_text = (
        f"Контрагент: {obligation.counterparty}\n"
        f"{type_text} {remaining_amount} {obligation.currency.value}\n\n"
        f"Введите сумму погашения\n"
    )

    await message.answer(
        answer_text,
        reply_markup= fsm_navigation_keyboard
    )

@router.message(RepayObligationState.amount)
async def amount_repay_obligation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    if message.text is None:

        await message.answer("Введите сумму погашения\n")

        return

    repay_amount_by_user = message.text.strip()

    if not repay_amount_by_user:

        await message.answer("Сумма погашения не может быть пустой\n")

        return

    try:

        repay_amount = validate_amount(repay_amount_by_user)

    except (ValueError, TypeError, InvalidOperation) as error:

        await message.answer(
            f"Ошибка проверки суммы погашения: {error}\n"
        )

        return

    data = await state.get_data()

    obligation_id = int(data["obligation_id"])

    obligation = obligation_repository.get_obligation_by_id(obligation_id, user.user_id)

    if obligation is None:

        await message.answer("Обязательство не найдено в базе\n")

        return

    if not obligation.is_active:

        await message.answer("Обязательство деактивировано\n")

        return

    if obligation.remaining_amount <= 0:

        await message.answer("Обязательство уже полностью погашено\n")

        return

    if obligation.obligation_type.value != data["obligation_type"]:

        await message.answer("Тип обязательства не соответствует выбранному\n")

        return

    if repay_amount > obligation.remaining_amount:

        await message.answer("Введенная сумма больше чем оставшаяся сумма обязательства\n")

        return

    currency = obligation.currency.value

    accounts = account_repository.get_active_accounts(user.user_id)

    if not accounts:

        await message.answer("У пользователя нет активных счетов\n")

        return

    accounts_by_currency = []

    for account in accounts:

        if account.currency == currency:

            accounts_by_currency.append(account)

    if not accounts_by_currency:

        await message.answer("Нет счетов с соответствующей обязательству валютой\n")

        return

    await state.update_data(repay_amount = str(repay_amount))

    await state.set_state(RepayObligationState.account)

    await message.answer(
        "Выберите счёт для погашения обязательства\n",
        reply_markup= accounts_select_keyboard(accounts_by_currency)
    )

@router.message(RepayObligationState.account)
async def account_repay_obligation(message : Message, state : FSMContext) -> None:

    if message.text is None:

        await message.answer("Выберите счёт для погашения обязательства\n")

        return

    message_by_user = message.text.strip()

    if not message_by_user:

        await message.answer("Счёт для погашения обязательства не может быть пустым\n")

        return

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    data = await state.get_data()

    data_obligation_type = data["obligation_type"]
    data_obligation_id = int(data["obligation_id"])
    data_repay_amount = Decimal(data["repay_amount"])

    obligation = obligation_repository.get_obligation_by_id(data_obligation_id, user.user_id)

    if obligation is None:

        await message.answer("Обязательство не найдено\n")

        return

    if not obligation.is_active:

        await message.answer("Обязательство деактивировано\n")

        return

    if obligation.remaining_amount <= 0:

        await message.answer("Обязательство уже полностью погашено\n")

        return

    if obligation.obligation_type.value != data_obligation_type:

        await message.answer("Тип обязательства не соответствует выбранному\n")

        return

    if data_repay_amount > obligation.remaining_amount:

        await message.answer("Сумма погашения не может быть больше оставшейся суммы\n")

        return

    accounts = account_repository.get_active_accounts(user.user_id)

    if not accounts:

        await message.answer("У пользователя нет активных счетов\n")

        return

    currency = obligation.currency.value

    selected_accounts = []

    for account in accounts:

        if account.currency != currency:

            continue

        if account.product_name is not None:

            button_text = f"{account.source}\n{account.product_name}"

        else:

            button_text = account.source

        if button_text == message_by_user:

            selected_accounts.append(account)

    if not selected_accounts:

        await message.answer(
            "Выбранный счёт не найден\n"
        )

        return

    if len(selected_accounts) > 1:

        await message.answer(
            "Найдено несколько счетов с одинаковым названием.\n"
            "Невозможно однозначно определить счёт.\n"
        )

        return

    selected_account = selected_accounts[0]

    if obligation.obligation_type == ObligationType.DEBT:

        if selected_account.balance < data_repay_amount:

            balance_text = f"{selected_account.balance:,.2f}".replace(",", " ")

            amount_text = f"{data_repay_amount:,.2f}".replace(",", " ")

            answer_text = (
                "Недостаточно средств на выбранном счёте.\n\n"
                f"Доступно: {balance_text} {currency}\n"
                f"Необходимо: {amount_text} {currency}\n\n"
                "Выберите другой счёт или вернитесь назад.\n"
            )

            await message.answer(answer_text)

            return

    await state.update_data(account_id = selected_account.object_number)

    await state.set_state(RepayObligationState.repayment_date)

    await message.answer(
        "Введите дату погашения обязательства в формате ДД.ММ.ГГГГ\n",
        reply_markup= fsm_navigation_keyboard
    )

@router.message(RepayObligationState.repayment_date)
async def repayment_date_repay_obligation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    if message.text is None:

        await message.answer("Введите дату погашения обязательства в формате ДД.ММ.ГГГГ\n")

        return

    message_by_user = message.text.strip()

    if not message_by_user:

        await message.answer("Дата погашения обязательства не может быть пустой\n")

        return

    try:

        repayment_date = datetime.strptime(message_by_user, "%d.%m.%Y").date()

    except ValueError:

        await message.answer("Введите дату в корректном формате ДД.ММ.ГГГГ\n")

        return

    if repayment_date > date.today():

        await message.answer("Дата погашения обязательства не может быть в будущем\n")

        return

    data = await state.get_data()

    obligation_id = int(data["obligation_id"])
    obligation_type = data["obligation_type"]
    account_id = int(data["account_id"])
    repay_amount = Decimal(data["repay_amount"])

    obligation = obligation_repository.get_obligation_by_id(obligation_id, user.user_id)

    if obligation is None:

        await message.answer("Обязательство не найдено\n")

        return

    if not obligation.is_active:

        await message.answer("Обязательство деактивированно\n")

        return

    if obligation.remaining_amount <= 0:

        await message.answer("Обязательство уже полностью погашено\n")

        return

    if obligation.obligation_type.value != obligation_type:

        await message.answer("Тип обязательства не соответствует выбранному\n")

        return

    if repayment_date < obligation.start_date:

        await message.answer("Дата погашения обязательства не может быть раньше даты начала обязательства\n")

        return

    currency = obligation.currency.value

    account = account_repository.get_account_by_id(account_id, user.user_id)

    if account is None:

        await message.answer("Запрашиваемый счёт не найден\n")

        return

    if not account.is_active:

        await message.answer("Запрашиваемый счёт деактивирован\n")

        return

    if currency != account.currency:

        await message.answer("Валюта счёта не соответствует валюте обязательства\n")

        return

    if obligation.remaining_amount < repay_amount:

        await message.answer("Сумма погашения превышает оставшуюся сумму обязательства\n")

        return

    current_balance = account.balance

    if obligation.obligation_type == ObligationType.DEBT:

        if current_balance < repay_amount:

            await message.answer("Недостаточно средств на выбранном счёте\n")

            return

        expected_balance = current_balance - repay_amount

        obligation_type_text = "🔴 ДОЛГ"

    elif obligation.obligation_type == ObligationType.LOAN:

        expected_balance = current_balance + repay_amount

        obligation_type_text = "🟢 ЗАЙМ"

    else:

        await message.answer("Неизвестный тип обязательства\n")

        return

    initial_amount = obligation.amount

    current_remaining_amount = obligation.remaining_amount

    expected_remaining_amount = current_remaining_amount - repay_amount

    total_repaid_amount = initial_amount - expected_remaining_amount

    repayment_percent = (total_repaid_amount / initial_amount) * 100

    amount_text = f"{initial_amount:,.2f}".replace(",", " ")
    current_remaining_amount_text = f"{current_remaining_amount:,.2f}".replace(",", " ")
    repay_amount_text = f"{repay_amount:,.2f}".replace(",", " ")
    expected_remaining_amount_text = f"{expected_remaining_amount:,.2f}".replace(",", " ")
    total_repaid_amount_text = f"{total_repaid_amount:,.2f}".replace(",", " ")
    current_balance_text = f"{current_balance:,.2f}".replace(",", " ")
    expected_balance_text = f"{expected_balance:,.2f}".replace(",", " ")
    repayment_date_text = repayment_date.strftime("%d.%m.%Y")
    account_name = (
        f"{account.source} - {account.product_name}"
        if account.product_name is not None
        else account.source
    )

    if expected_remaining_amount == 0:

        repayment_type = "Полное погашение" 

    else:

        repayment_type = "Частичное погашение" 

    answer_text = (
        "Погашение обязательства\n\n"
        f"{obligation_type_text}\n"
        f"Контрагент: {obligation.counterparty}\n"
        f"Счёт: {account_name}\n"
        f"Дата погашения: {repayment_date_text}\n"
        f"Тип операции: {repayment_type}\n\n"
        f"Изменение обязательства:\n\n"
        f"Первоначальная сумма: {amount_text} {obligation.currency.value}\n"
        f"Осталось погасить: {current_remaining_amount_text} {obligation.currency.value}\n"
        f"Вносимая сумма: {repay_amount_text} {obligation.currency.value}\n"
        f"Ожидаемый остаток: {expected_remaining_amount_text} {obligation.currency.value}\n"
        f"Всего погашено: {total_repaid_amount_text} {obligation.currency.value}\n"
        f"Общий прогресс погашения: {repayment_percent:.1f}%\n\n"
        "Изменение баланса: \n\n"
        f"Текущий баланс счёта: {current_balance_text} {account.currency}\n"
        f"Ожидаемый баланс счёта: {expected_balance_text} {account.currency}\n\n"
        "Проверьте введенные данные перед подтверждением операции"
    )

    await state.update_data(repayment_date = repayment_date.isoformat())

    await state.set_state(RepayObligationState.confirmation)

    await message.answer(
        answer_text,
        reply_markup= obligation_confirm_keyboard
    )

@router.message(RepayObligationState.confirmation, F.text == "✅ Подтвердить обязательство")
async def confirmation_repay_obligation(message : Message, state : FSMContext) -> None:

    user = await get_active_user(message, obligations_keyboard)

    if user is None:

        return

    data = await state.get_data()

    try:

        obligation_id = int(data["obligation_id"])
        obligation_type = data["obligation_type"]
        account_id = int(data["account_id"])
        repay_amount = Decimal(data["repay_amount"])
        repayment_date = date.fromisoformat(data["repayment_date"])

        obligation = obligation_repository.get_obligation_by_id(obligation_id, user.user_id)

        account = account_repository.get_account_by_id(account_id, user.user_id)

        if obligation is None:

            raise ValueError("Обязательство не найдено")

        if account is None:

            raise ValueError("Выбранный счёт не найден")

        if not obligation.is_active:

            raise ValueError("Обязательство деактивировано")

        if not account.is_active:

            raise ValueError("Счёт деактивирован")

        if obligation.obligation_type.value != obligation_type:

            raise ValueError("Несоответствие типа обязательства ранее введенным данным")

        if account.currency != obligation.currency.value:

            raise ValueError("Валюта обязательства не соответствует валюте счёта")

        obligation_service.repay_obligation(
            obligation_id,
            account,
            repay_amount,
            repayment_date,
            user.user_id
        )

    except (TypeError, ValueError, InvalidOperation) as error:

        await message.answer(
            f"Ошибка погашения обязательства: {error}\n"
        )

        return

    except KeyError:

        await state.clear()

        await message.answer(
            "Данные операции неполные. Начните погашение заново.",
            reply_markup= obligations_keyboard
        )

        return

    except sqlite3.Error:

        await message.answer(
            "Ошибка базы данных. Попробуйте повторить операцию"
        )

        return

    await state.clear()

    try:

        updated_obligation = obligation_repository.get_obligation_by_id(obligation_id, user.user_id)

        updated_account = account_repository.get_account_by_id(account_id, user.user_id)

        if updated_obligation is None:

            raise ValueError("Обновленное обязательство не найдено")

        if updated_account is None:

            raise ValueError("Обновленный счёт не найден")

    except (ValueError, sqlite3.Error):

        await message.answer(
            "Погашение успешно выполнено\n"
            "Не удалось получить обновлённые данные",
            reply_markup= obligations_keyboard
        )

        return

    remaining_amount = updated_obligation.remaining_amount
    total_repaid_amount = updated_obligation.amount - remaining_amount
    repayment_percent = (total_repaid_amount / updated_obligation.amount * 100)
    current_balance = updated_account.balance

    if updated_obligation.obligation_type == ObligationType.DEBT:

        obligation_type_text = "🔴 ДОЛГ"

    elif updated_obligation.obligation_type == ObligationType.LOAN:

        obligation_type_text = "🟢 ЗАЙМ"

    else:

        obligation_type_text = "Неизвестный тип обязательства"

    if remaining_amount == 0:

        repayment_type = "Полное погашение"

    else:

        repayment_type = "Частичное погашение"


    initial_amount_text = f"{updated_obligation.amount:,.2f}".replace(",", " ")
    repay_amount_text = f"{repay_amount:,.2f}".replace(",", " ")
    remaining_amount_text = f"{remaining_amount:,.2f}".replace(",", " ")
    total_repaid_amount_text = f"{total_repaid_amount:,.2f}".replace(",", " ")
    current_balance_text = f"{current_balance:,.2f}".replace(",", " ")
    repayment_percent_text = f"{repayment_percent:.1f}"
    currency_text = updated_obligation.currency.value

    if updated_account.product_name is not None:

        account_name = (
            f"{updated_account.source} - "
            f"{updated_account.product_name}"
        )

    else:

        account_name = updated_account.source

    status_text = ("Активно" if updated_obligation.is_active else "Обязательство закрыто")

    answer_text = (
        "✅ Погашение успешно выполнено\n\n"
        f"{obligation_type_text}\n"
        f"Контрагент: {updated_obligation.counterparty}\n"
        f"Тип операции: {repayment_type}\n\n"
        f"Первоначальная сумма: {initial_amount_text} {currency_text}\n"
        f"Сумма погашения: {repay_amount_text} {currency_text}\n"
        f"Остаток обязательства: {remaining_amount_text} {currency_text}\n"
        f"Всего погашено: {total_repaid_amount_text} {currency_text}\n"
        f"Прогресс погашения: {repayment_percent_text} %\n\n"
        f"Счёт: {account_name}\n"
        f"Текущий баланс: {current_balance_text} {currency_text}\n"
        f"Статус: {status_text}"
    )

    await message.answer(
        answer_text,
        reply_markup= obligations_keyboard
    )