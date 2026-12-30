from obligation_repository import ObligationRepository
from transaction_repository import TransactionRepository
from account_repository import AccountRepository

from obligation import Obligation, ObligationType
from transaction import Transaction, OperationType
from account import Account

from database import get_connection

from decimal import Decimal
from datetime import date

from utils.validation import validate_id, validate_amount

class ObligationService:

    def __init__(self, obligation_repository : ObligationRepository, transaction_repository : TransactionRepository, account_repository : AccountRepository):

        self.obligation_repository = obligation_repository
        self.transaction_repository = transaction_repository
        self.account_repository = account_repository

    def register_existing_obligation(self, obligation : Obligation, user_id : int) -> int:

        if not isinstance(obligation, Obligation):
            raise TypeError("Обязательство должно быть объектом Obligation")

        if obligation.obligation_id is not None:
            raise ValueError("Обязательство уже имеет идентификатор")

        if user_id is None:
            raise ValueError("Идентификатор пользователя обязателен")

        validate_id(user_id= user_id)

        if obligation.user_id != user_id:
            raise ValueError("Обязательство не принадлежит указанному пользователю")

        return self.obligation_repository.add_obligation(obligation, user_id)

    def create_obligation(self, obligation : Obligation, account : Account, user_id : int) -> int:
        """Функция создает новое обязательство"""

        if not isinstance(obligation, Obligation):
            raise TypeError("Обязательство должно быть объектом Obligation")

        if not isinstance(account, Account):
            raise TypeError("Счёт должен быть объектом Аккаунт")

        if obligation.obligation_id is not None:
            raise ValueError("обязательство уже имеет идентификатор")

        if account.object_number is None:
            raise ValueError("Счёт должен быть сохранен в базе")

        if user_id is None:
            raise ValueError("Идентификатор пользователя обязателен")

        validate_id(account_id= account.object_number,
                    user_id= user_id)

        if obligation.user_id != user_id:
            raise ValueError("Обязательство не принадлежит указанному пользователю")

        if account.user_id != user_id:
            raise ValueError("Счёт не принадлежит указанному пользователю")

        if not obligation.is_active:
            raise ValueError("Обязательство деактивировано")

        if obligation.remaining_amount != obligation.amount:
            raise ValueError("Остаток нового обязательства должен быть равен первоначальной сумме")

        transaction : Transaction | None = None

        connection = get_connection()

        try:

            connection.execute(
                """
                BEGIN IMMEDIATE
                """
            )

            actual_account = self.account_repository.get_account_by_id_in_transaction(account_id= account.object_number,
                                                                                      connection= connection,
                                                                                      user_id= user_id)

            if actual_account is None:
                raise ValueError("Аккаунт не найден")

            if not actual_account.is_active:
                raise ValueError("Аккаунт деактивирован")

            if obligation.currency.value != actual_account.currency:
                raise ValueError("Валюта счёта должна совпадать с валютой обязательства")

            if obligation.obligation_type == ObligationType.DEBT:

                transaction = Transaction(action_date= obligation.start_date,
                                          amount= obligation.amount,
                                          operation= OperationType.INCOME,
                                          category=ObligationType.DEBT.value,
                                          account= actual_account,
                                          comment= f"Получил деньги в долг: {obligation.counterparty}",
                                          transaction_id= None,
                                          transfer_id= None,
                                          is_active= True)

                self.account_repository.increase_balance_in_transaction(account_id= actual_account.object_number,
                                                                        amount= obligation.amount,
                                                                        user_id= user_id,
                                                                        connection= connection)

            elif obligation.obligation_type == ObligationType.LOAN:

                transaction = Transaction(action_date= obligation.start_date,
                                          amount= obligation.amount,
                                          operation= OperationType.EXPENSE,
                                          category= ObligationType.LOAN.value,
                                          account= actual_account,
                                          comment= f"Выдача займа: {obligation.counterparty}",
                                          transaction_id= None,
                                          transfer_id= None,
                                          is_active= True)

                self.account_repository.decrease_balance_in_transaction(account_id= actual_account.object_number,
                                                                        amount= obligation.amount,
                                                                        user_id= user_id,
                                                                        connection= connection)

            else:
                raise ValueError("Неизвестный тип обязательства")

            self.obligation_repository.add_obligation_in_transaction(obligation= obligation,
                                                                     connection= connection,
                                                                     user_id= user_id)

            self.transaction_repository.add_transaction_in_transaction(transaction= transaction,
                                                                       user_id= user_id,
                                                                       connection= connection)
            
            connection.commit()

            return obligation.obligation_id

        except Exception:

            connection.rollback()

            obligation.obligation_id = None

            if transaction is not None:
                transaction.transaction_id = None
            raise

        finally:

            connection.close()
        
    def repay_obligation(self, obligation_id : int, account : Account, repayment_amount : Decimal | str, repayment_date : date, user_id : int) -> None:
        """Функция выполняет частичное или полное погашение обязательства"""

        if obligation_id is None or user_id is None:
            raise ValueError("Идентификаторы обязательства и пользователя обязательны")

        validate_id(obligation_id= obligation_id, user_id= user_id)

        if not isinstance(account, Account):
            raise TypeError("Счёт должен быть объектом Account")

        if account.object_number is None:
            raise ValueError("Счёт должен быть сохранен в базе")

        validate_id(account_id=account.object_number)

        pure_amount = validate_amount(repayment_amount)

        if type(repayment_date) is not date:
            raise TypeError("Дата погашения должна быть объектом date")

        if account.user_id != user_id:
            raise ValueError("Счёт не принадлежит указанному пользователю")

        transaction : Transaction | None = None

        connection = get_connection()

        try:

            connection.execute(
                """
                BEGIN IMMEDIATE
                """
            )

            actual_account = self.account_repository.get_account_by_id_in_transaction(account_id= account.object_number, connection= connection, user_id= user_id)

            obligation = self.obligation_repository.get_obligation_by_id_in_transaction(obligation_id= obligation_id, user_id= user_id, connection= connection)

            if actual_account is None:
                raise ValueError("Аккаунт не найден")

            if not actual_account.is_active:
                raise ValueError("Аккаунт деактивирован")

            if obligation is None:
                raise ValueError("Обязательство не найдено")

            if not obligation.is_active:
                raise ValueError("Обязательство уже закрыто")

            if obligation.currency.value != actual_account.currency:
                raise ValueError("Валюта счёта должна совпадать с валютой обязательства")

            if pure_amount > obligation.remaining_amount:
                raise ValueError("Сумма погашения превышает остаток обязательства")

            if repayment_date < obligation.start_date:
                raise ValueError("Дата погашения не может быть раньше даты возникновения обязательства")

            if repayment_date > date.today():
                raise ValueError("Дата погашения не может быть в будущем")

            if obligation.obligation_type == ObligationType.DEBT:

                transaction = Transaction(action_date= repayment_date,
                                          amount= pure_amount,
                                          operation= OperationType.EXPENSE,
                                          category= ObligationType.DEBT.value,
                                          account= actual_account,
                                          comment= f"Погашение долга {obligation.counterparty}",
                                          transaction_id= None,
                                          transfer_id= None,
                                          is_active= True)

                self.account_repository.decrease_balance_in_transaction(account_id= actual_account.object_number,
                                                                        amount= pure_amount,
                                                                        user_id= user_id,
                                                                        connection= connection)

            elif obligation.obligation_type == ObligationType.LOAN:

                transaction = Transaction(action_date= repayment_date,
                                        amount= pure_amount,
                                        operation= OperationType.INCOME,
                                        category= ObligationType.LOAN.value,
                                        account= actual_account,
                                        comment= f"Возврат займа {obligation.counterparty}",
                                        transaction_id= None,
                                        transfer_id= None,
                                        is_active= True)

                self.account_repository.increase_balance_in_transaction(account_id= actual_account.object_number,
                                                                        amount= pure_amount,
                                                                        user_id= user_id,
                                                                        connection= connection)

            else:

                raise ValueError("Неизвестный тип обязательства")

            self.obligation_repository.decrease_remaining_amount_in_transaction(obligation_id= obligation_id,
                                                                                amount= pure_amount,
                                                                                user_id= user_id,
                                                                                connection= connection)

            self.transaction_repository.add_transaction_in_transaction(transaction= transaction,
                                                                       user_id= user_id,
                                                                       connection= connection)

            connection.commit()

        except Exception:

            connection.rollback()

            if transaction is not None:
                transaction.transaction_id = None
            raise

        finally:

            connection.close()