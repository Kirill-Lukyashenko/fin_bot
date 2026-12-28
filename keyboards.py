from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from obligation import CurrencyType

def accounts_select_keyboard(accounts) -> ReplyKeyboardMarkup:

    builder = ReplyKeyboardBuilder()

    for account in accounts:

        if account.product_name is not None:

            button_text = f"{account.source}\n{account.product_name}"

        else:

            button_text = account.source

        builder.add(
            KeyboardButton(text=button_text)
        )

    if len(accounts) <= 4:
        builder.adjust(1)
    else:
        builder.adjust(2)

    builder.row(
        KeyboardButton(text="⬅️ Назад"),
        KeyboardButton(text="❌ Отмена")
    )

    return builder.as_markup(
        resize_keyboard=True
    )

def obligations_select_keyboard(obligations) -> ReplyKeyboardMarkup:

    builder = ReplyKeyboardBuilder()

    for obligation in obligations:

        amount_text = f"{obligation.remaining_amount:,.2f}".replace(",", " ")

        button_text = (
            f"#{obligation.obligation_id} - {obligation.counterparty}\n"
            f"{amount_text} {obligation.currency.value}"
        )

        builder.add(
            KeyboardButton(text = button_text)
        )

    if len(obligations) <= 4:
        builder.adjust(1)
    else:
        builder.adjust(2)

    builder.row(
        KeyboardButton(text="⬅️ Назад"),
        KeyboardButton(text="❌ Отмена")
    )

    return builder.as_markup(
        resize_keyboard = True
    )    

def currency_select_keyboard() -> ReplyKeyboardMarkup:

    builder = ReplyKeyboardBuilder()

    for currency in CurrencyType:

        builder.add(KeyboardButton(text = currency.value))

    builder.adjust(3)
    
    builder.row(
        KeyboardButton(text="⬅️ Назад"),
        KeyboardButton(text="❌ Отмена")
    )

    return builder.as_markup(
        resize_keyboard=True
    )


main_keyboard = ReplyKeyboardMarkup(
    keyboard= [
        [
            KeyboardButton(text= "💰 Счета")
        ],
        [
            KeyboardButton(text= "📥 Доход"),
            KeyboardButton(text= "📤 Расход")
        ],
        [
            KeyboardButton(text= "♻️ Перевод"),
            KeyboardButton(text= "📝 Обязательства")
        ],
        [
            KeyboardButton(text= "📊 Статистика"),
            KeyboardButton(text= "⚙️ Настройки")
        ],
    ],
    resize_keyboard= True
)

accounts_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "Создать счёт")
        ],
        [
            KeyboardButton(text= "Получить список счетов"),
            KeyboardButton(text= "Получить счёт по идентификатору")
        ],
        [
            KeyboardButton(text= "В главное меню")
        ],
    ],
    resize_keyboard=  True
)

fsm_navigation_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "⬅️ Назад")
        ],
        [
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

account_confirm_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "✅ Создать счёт")
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

operation_confirm_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "✅ Подтвердить операцию")
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

transfer_confirm_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "✅ Подтвердить перевод")
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

deactivate_confirm_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "✅ Подтвердить деактивацию")
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

statistics_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Доходы за сегодня"),
            KeyboardButton(text="Расходы за сегодня"),
        ],
        [
            KeyboardButton(text="Доходы за текущую неделю🔞"),
            KeyboardButton(text="Расходы за текущую неделю🔞")
        ],
        [
            KeyboardButton(text="Доходы за текущий месяц🔞"),
            KeyboardButton(text="Расходы за текущий месяц🔞")
        ],
        [
            KeyboardButton(text="Сумма на всех счетах")
        ],
        [
            KeyboardButton(text="Главное меню")
        ],
    ],
    resize_keyboard= True
)

settings_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="Деактивировать счёт")
        ],
        [
            KeyboardButton(text="Восстановить счёт🔞")
        ],
        [
            KeyboardButton(text="Главное меню")
        ],
    ],
    resize_keyboard= True
)

obligations_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📥 Долг"),
            KeyboardButton(text="📤 Займ")
        ],
        [
            KeyboardButton(text="📨Добавить существующее"),
            KeyboardButton(text="💸Погасить обязательство")
        ],
        [
            KeyboardButton(text="📙 Список обязательств")
        ],
        [
            KeyboardButton(text="Статистика обязательств")
        ],
        [
            KeyboardButton(text="Главное меню")
        ],
    ],
    resize_keyboard= True
)

obligation_type_keyboard = ReplyKeyboardMarkup(
    keyboard= [
        [
            KeyboardButton(text="📥 Долг"),
            KeyboardButton(text="📤 Займ")            
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

fsm_option_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "➡️ Пропустить")
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

obligation_confirm_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text= "✅ Подтвердить обязательство")
        ],
        [
            KeyboardButton(text= "⬅️ Назад"),
            KeyboardButton(text= "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)

repay_obligation_type_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text = "📥 Долг"),
            KeyboardButton(text = "📤 Займ")
        ],
        [
            KeyboardButton(text = "⬅️ Назад"),
            KeyboardButton(text = "❌ Отмена")
        ],
    ],
    resize_keyboard= True
)