type RawExpense = {
  payer: string;
  amountCents: number;
  participants: string[];
};

type Expense = {
  payer: string;
  amountCents: number;
  participants: string[];
};

type Transfer = {
  from: string;
  to: string;
  amountCents: number;
};
