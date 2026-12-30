import { categories, typeNames } from '../options'

export type Filters = {
  from: string
  to: string
  shop: string
  category: string
  type: string
  status: string
}

type Props = {
  filters: Filters
  shops: string[]
  onChange: (name: string, value: string) => void
}

const inputStyle = 'mt-1 w-full rounded-lg border border-slate-400 bg-white px-3 py-2'

function TransactionFilters({ filters, shops, onChange }: Props) {
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
      <div>
        <label htmlFor="from" className="font-medium">From</label>
        <input id="from" type="date" value={filters.from} max={filters.to}
          onChange={(e) => onChange('from', e.target.value)} className={inputStyle} />
      </div>

      <div>
        <label htmlFor="to" className="font-medium">To</label>
        <input id="to" type="date" value={filters.to} min={filters.from}
          onChange={(e) => onChange('to', e.target.value)} className={inputStyle} />
      </div>

      <div>
        <label htmlFor="shop" className="font-medium">Shop</label>
        <select id="shop" value={filters.shop}
          onChange={(e) => onChange('shop', e.target.value)} className={inputStyle}>
          <option value="">All</option>
          {shops.map((shop) => <option key={shop}>{shop}</option>)}
        </select>
      </div>

      <div>
        <label htmlFor="category" className="font-medium">Category</label>
        <select id="category" value={filters.category}
          onChange={(e) => onChange('category', e.target.value)} className={inputStyle}>
          <option value="">All</option>
          {categories.map((category) => <option key={category}>{category}</option>)}
        </select>
      </div>

      <div>
        <label htmlFor="type" className="font-medium">Type</label>
        <select id="type" value={filters.type}
          onChange={(e) => onChange('type', e.target.value)} className={inputStyle}>
          <option value="">All</option>
          {Object.entries(typeNames).map(([value, name]) => (
            <option key={value} value={value}>{name}</option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="status" className="font-medium">Status</label>
        <select id="status" value={filters.status}
          onChange={(e) => onChange('status', e.target.value)} className={inputStyle}>
          <option value="">All</option>
          <option value="review">Needs review</option>
        </select>
      </div>
    </div>
  )
}

export default TransactionFilters