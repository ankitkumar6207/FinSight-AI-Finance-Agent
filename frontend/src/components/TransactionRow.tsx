import { useState } from 'react'
import { deleteTransaction, updateTransaction, type Transaction } from '../api'

const categories = ['Food', 'Shopping', 'Travel', 'Subscription', 'Bills', 'Health', 'Other']
const typeNames: Record<string, string> = {
  transaction: 'Payment',
  refund: 'Refund',
  card_bill: 'Card bill',
}
const inputStyle = 'w-full min-w-32 rounded border border-slate-400 px-2 py-1'

function formatDate(date: string | null) {
  if (!date) return '–'
  return new Date(date).toLocaleDateString('en-IN', { dateStyle: 'medium', timeZone: 'UTC' })
}

function formatAmount(transaction: Transaction) {
  if (!transaction.amount) return '–'

  const amount = Number(transaction.amount).toLocaleString('en-IN', {
    style: 'currency',
    currency: 'INR',
  })
  return transaction.type === 'refund' ? `+${amount}` : amount
}

type Props = {
  transaction: Transaction
  onChanged: () => void
}

function TransactionRow({ transaction, onChanged }: Props) {
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')

  async function handleSave(formData: FormData) {
    const category = formData.get('category')

    try {
      await updateTransaction(transaction.id, {
        transaction_date: formData.get('date') || undefined,
        merchant: formData.get('merchant') || undefined,
        type: formData.get('type'),
        amount: formData.get('amount') || undefined,
        // Send the category only if the user changed it
        category: category === transaction.category ? undefined : category,
      })
      setEditing(false)
      setError('')
      onChanged()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function handleDelete() {
    const name = transaction.merchant ?? 'Unknown shop'
    if (!window.confirm(`Delete ${name}, ${formatAmount(transaction)}? This can't be undone.`)) return

    try {
      await deleteTransaction(transaction.id)
      onChanged()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  if (editing) {
    const formId = `edit-${transaction.id}`

    return (
      <tr className="border-t border-slate-200 bg-blue-50">
        <td className="p-3">
          <input form={formId} name="date" type="date" aria-label="Date"
            defaultValue={transaction.transaction_date ?? ''} className={inputStyle} />
        </td>
        <td className="p-3">
          <input form={formId} name="merchant" aria-label="Shop" maxLength={200}
            defaultValue={transaction.merchant ?? ''} className={inputStyle} />
        </td>
        <td className="p-3">
          <select form={formId} name="category" aria-label="Category"
            defaultValue={transaction.category} className={inputStyle}>
            {categories.map((name) => <option key={name}>{name}</option>)}
          </select>
        </td>
        <td className="p-3">
          <select form={formId} name="type" aria-label="Type"
            defaultValue={transaction.type} className={inputStyle}>
            {Object.entries(typeNames).map(([value, name]) => (
              <option key={value} value={value}>{name}</option>
            ))}
          </select>
        </td>
        <td className="p-3">
          <input form={formId} name="amount" type="number" step="0.01" min="0.01" aria-label="Amount"
            defaultValue={transaction.amount ?? ''} className={inputStyle} />
        </td>
        <td className="p-3">
          <form id={formId} action={handleSave} className="flex gap-3">
            <button className="font-semibold text-blue-700 underline">Save</button>
            <button type="button" onClick={() => setEditing(false)} className="underline">
              Cancel
            </button>
          </form>
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        </td>
      </tr>
    )
  }

  return (
    <tr className={transaction.needs_review ? 'border-t border-slate-200 bg-amber-50' : 'border-t border-slate-200'}>
      <td className="whitespace-nowrap p-3">{formatDate(transaction.transaction_date)}</td>
      <td className="p-3">
        {transaction.merchant ?? 'Unknown shop'}
        {transaction.needs_review && (
          <span className="ml-2 whitespace-nowrap rounded bg-amber-200 px-2 py-1 text-sm">Needs review</span>
        )}
      </td>
      <td className="p-3">{transaction.category}</td>
      <td className="p-3">{typeNames[transaction.type]}</td>
      <td className={`whitespace-nowrap p-3 text-right font-semibold ${transaction.type === 'refund' ? 'text-green-800' : ''}`}>
        {formatAmount(transaction)}
      </td>
      <td className="p-3">
        <div className="flex gap-3">
          <button onClick={() => setEditing(true)} className="text-blue-700 underline">Edit</button>
          <button onClick={handleDelete} className="text-red-700 underline">Delete</button>
        </div>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      </td>
    </tr>
  )
}

export default TransactionRow