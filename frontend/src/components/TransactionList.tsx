import type { Transaction, TransactionType } from '../types'

interface TransactionListProps {
  transactions: Transaction[]
  onDelete: (id: number) => void
  onEdit: (transaction: Transaction) => void
  search: string
  typeFilter: 'all' | TransactionType
  onSearchChange: (value: string) => void
  onTypeFilterChange: (value: 'all' | TransactionType) => void
}

export default function TransactionList({
  transactions,
  onDelete,
  onEdit,
  search,
  typeFilter,
  onSearchChange,
  onTypeFilterChange,
}: TransactionListProps) {
  const filteredTransactions = transactions.filter((t) => {
    const matchesSearch = t.title.toLowerCase().includes(search.toLowerCase())
    const matchesType = typeFilter === 'all' || t.type === typeFilter
    return matchesSearch && matchesType
  })

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return date.toLocaleDateString('ru-RU', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  }

  const formatAmount = (amount: number | string, type: TransactionType) => {
    const numAmount = typeof amount === 'string' ? parseFloat(amount) : amount
    const symbol = type === 'income' ? '+' : '-'
    return `${symbol}${numAmount.toFixed(2)}`
  }

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-6 gap-4">
        <h2 className="text-lg font-semibold text-gray-900">Transactions</h2>

        <div className="flex flex-col sm:flex-row gap-2 w-full sm:w-auto">
          <input
            type="text"
            placeholder="Search transactions..."
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            className="w-full sm:w-64 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />

          <select
            value={typeFilter}
            onChange={(e) => onTypeFilterChange(e.target.value as 'all' | TransactionType)}
            className="w-full sm:w-40 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            <option value="all">All</option>
            <option value="expense">Expenses</option>
            <option value="income">Income</option>
          </select>
        </div>
      </div>

      <div className="space-y-3">
        {filteredTransactions.length === 0 ? (
          <p className="text-gray-500 text-center py-8">No transactions found</p>
        ) : (
          filteredTransactions.map((transaction) => (
            <div
              key={transaction.id}
              className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <div className="flex items-center gap-4">
                <div
                  className={`w-12 h-12 rounded-full flex items-center justify-center text-lg font-bold ${
                    transaction.type === 'income'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-red-100 text-red-700'
                  }`}
                >
                  {transaction.type === 'income' ? '+' : '-'}
                </div>

                <div>
                  <h3 className="text-gray-900 font-medium">{transaction.title}</h3>
                  <p className="text-sm text-gray-500 mt-1">
                    {formatDate(transaction.transaction_date)}
                    {transaction.group_id && (
                      <span className="ml-2 text-gray-400">
                        • Group #{typeof transaction.group_id === 'number' ? transaction.group_id : parseInt(String(transaction.group_id))}
                      </span>
                    )}
                  </p>
                  {transaction.description && (
                    <p className="text-sm text-gray-600 mt-1 line-clamp-1">
                      {transaction.description}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-4">
                <span
                  className={`text-lg font-semibold ${
                    transaction.type === 'income' ? 'text-green-600' : 'text-red-600'
                  }`}
                >
                  {formatAmount(transaction.amount, transaction.type)}
                </span>

                <div className="flex gap-2">
                  <button
                    onClick={() => onEdit(transaction)}
                    className="text-indigo-600 hover:text-indigo-800 text-sm font-medium"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => onDelete(transaction.id)}
                    className="text-red-600 hover:text-red-800 text-sm font-medium"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
