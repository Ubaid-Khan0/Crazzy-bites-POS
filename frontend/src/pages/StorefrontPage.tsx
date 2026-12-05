import { type FormEvent, useEffect, useMemo, useRef, useState } from 'react'

import { BagIcon, CloseIcon, MinusIcon, PlusIcon } from '../components/Icons'
import {
  addCartItem,
  fetchCheckoutOptions,
  fetchMenu,
  loadCart,
  messageFromError,
  placeOrder,
  removeCartItem,
  updateCartItem,
} from '../lib/api'
import type { Cart, Category, CheckoutOptions, Menu, OrderReceipt, Product } from '../types/store'

const emptyCart: Cart = { id: 0, items: [], subtotal: '0.00' }

const money = (value: string | number) =>
  new Intl.NumberFormat('en-PK', { style: 'currency', currency: 'PKR', maximumFractionDigits: 0 }).format(
    Number(value),
  )

const categoryVisuals: Record<string, { label: string; accent: string; cover?: string }> = {
  pizza: { label: 'Hot & cheesy', accent: 'from-[#ff8a2a] to-[#ef3f2f]' },
  samosas: { label: 'Crispy bites', accent: 'from-[#ffbd35] to-[#f07821]' },
  burgers: { label: 'Big & juicy', accent: 'from-[#f26a2e] to-[#cf3426]' },
  fries: { label: 'Golden crunch', accent: 'from-[#ffd84d] to-[#f49a20]', cover: '/category-fries.jpg' },
  'frozen-items': { label: 'Stock your freezer', accent: 'from-[#55c7d9] to-[#327cb6]' },
  shawarma: { label: 'Rolled fresh', accent: 'from-[#ef9e37] to-[#c94a2b]', cover: '/category-shawarma.jpg' },
  deals: { label: 'More for less', accent: 'from-[#e94b35] to-[#8f252d]', cover: '/category-deals.jpg' },
}

function categoryVisual(category: Category) {
  return categoryVisuals[category.slug] ?? {
    label: 'Made fresh',
    accent: 'from-[#f1a52d] to-[#d85b2d]',
  }
}

function QuantityControl({
  value,
  onChange,
  disabled = false,
}: {
  value: number
  onChange: (value: number) => void
  disabled?: boolean
}) {
  return (
    <div className="inline-flex items-center rounded-full border border-ink/15 bg-white p-1">
      <button className="grid size-9 place-items-center rounded-full hover:bg-sun/15 disabled:opacity-30" onClick={() => onChange(value - 1)} disabled={disabled || value <= 1} aria-label="Decrease quantity"><MinusIcon className="size-4" /></button>
      <span className="w-8 text-center font-black tabular-nums">{value}</span>
      <button className="grid size-9 place-items-center rounded-full hover:bg-sun/15 disabled:opacity-30" onClick={() => onChange(value + 1)} disabled={disabled || value >= 50} aria-label="Increase quantity"><PlusIcon className="size-4" /></button>
    </div>
  )
}

function ProductCard({ product, onSelect }: { product: Product; onSelect: () => void }) {
  return (
    <article className="group flex min-h-80 flex-col overflow-hidden rounded-[1.75rem] border border-white/80 bg-white shadow-[0_18px_45px_rgba(105,66,13,.11)] transition duration-300 hover:-translate-y-1.5 hover:shadow-[0_26px_60px_rgba(105,66,13,.18)]">
      <div className="relative h-44 overflow-hidden bg-[linear-gradient(135deg,#ffd66b,#f27c4c)] p-5">
        {product.images[0] && <img src={product.images[0].url} alt={product.images[0].alt_text} className="absolute inset-0 size-full object-cover" />}
        {product.images[0] && <div className="absolute inset-0 bg-gradient-to-r from-ink/55 to-transparent" />}
        <div className="absolute -right-7 -top-12 size-36 rounded-full border-[22px] border-white/20" />
        <div className="absolute -bottom-12 left-10 size-28 rounded-full bg-white/10" />
        {product.is_featured && <span className="relative rounded-full bg-ink px-3 py-1.5 text-xs font-black uppercase tracking-wider text-white">Popular</span>}
        <span className="absolute bottom-3 right-5 text-5xl font-black text-white/90">{product.name.slice(0, 1).toUpperCase()}</span>
      </div>
      <div className="flex flex-1 flex-col p-5">
        <h3 className="text-xl font-black tracking-tight">{product.name}</h3>
        <p className="mt-2 line-clamp-2 text-sm leading-6 text-ink/60">{product.description || 'Prepared fresh when you order.'}</p>
        <div className="mt-auto flex items-end justify-between gap-4 pt-5">
          <div><p className="text-xs font-bold uppercase tracking-wider text-ink/45">From</p><p className="text-lg font-black text-chilli">{money(product.base_price)}</p></div>
          <button onClick={onSelect} className="grid size-11 place-items-center rounded-full bg-ink text-white transition hover:scale-105 hover:bg-chilli" aria-label={`Customize ${product.name}`}><PlusIcon /></button>
        </div>
      </div>
    </article>
  )
}

function ProductModal({ product, onClose, onAdded }: { product: Product; onClose: () => void; onAdded: (cart: Cart) => void }) {
  const [variantId, setVariantId] = useState<number | null>(null)
  const [selected, setSelected] = useState<Record<number, number[]>>({})
  const [quantity, setQuantity] = useState(1)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const selectionValid = product.modifier_groups.every((group) => {
    const count = selected[group.id]?.length ?? 0
    return count >= group.minimum_selections && count <= group.maximum_selections
  })
  const estimatedUnit = useMemo(() => {
    let total = Number(product.base_price)
    total += Number(product.variants.find((variant) => variant.id === variantId)?.price_adjustment ?? 0)
    for (const group of product.modifier_groups) {
      for (const option of group.options) if (selected[group.id]?.includes(option.id)) total += Number(option.price_adjustment)
    }
    return total
  }, [product, selected, variantId])

  function toggle(groupId: number, optionId: number, maximum: number) {
    setSelected((current) => {
      const values = current[groupId] ?? []
      if (values.includes(optionId)) return { ...current, [groupId]: values.filter((id) => id !== optionId) }
      if (maximum === 1) return { ...current, [groupId]: [optionId] }
      if (values.length >= maximum) return current
      return { ...current, [groupId]: [...values, optionId] }
    })
  }

  async function submit() {
    setBusy(true); setError('')
    try {
      const cart = await addCartItem({ product_id: product.id, variant_id: variantId, option_ids: Object.values(selected).flat(), quantity })
      onAdded(cart)
    } catch (reason) { setError(messageFromError(reason)); setBusy(false) }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-end bg-ink/55 p-0 backdrop-blur-sm sm:place-items-center sm:p-6" role="dialog" aria-modal="true" aria-labelledby="product-title" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div className="max-h-[92vh] w-full overflow-y-auto rounded-t-[2rem] bg-cream shadow-2xl sm:max-w-2xl sm:rounded-[2rem]">
        <div className="sticky top-0 z-10 flex items-start justify-between border-b border-ink/10 bg-cream/95 px-6 py-5 backdrop-blur">
          <div><p className="text-xs font-black uppercase tracking-[.18em] text-chilli">Make it yours</p><h2 id="product-title" className="mt-1 text-2xl font-black">{product.name}</h2></div>
          <button onClick={onClose} className="grid size-10 place-items-center rounded-full bg-white hover:bg-ink hover:text-white" aria-label="Close"><CloseIcon /></button>
        </div>
        <div className="space-y-7 p-6">
          {product.variants.length > 0 && <fieldset><legend className="font-black">Choose a size</legend><div className="mt-3 grid gap-2"><label className={`choice ${variantId === null ? 'choice-active' : ''}`}><input type="radio" name="variant" checked={variantId === null} onChange={() => setVariantId(null)} /><span>Regular</span><strong>{money(product.base_price)}</strong></label>{product.variants.map((variant) => <label key={variant.id} className={`choice ${variantId === variant.id ? 'choice-active' : ''}`}><input type="radio" name="variant" checked={variantId === variant.id} onChange={() => setVariantId(variant.id)} /><span>{variant.name}</span><strong>+ {money(variant.price_adjustment)}</strong></label>)}</div></fieldset>}
          {product.modifier_groups.map((group) => <fieldset key={group.id}><div className="flex items-center justify-between gap-4"><legend className="font-black">{group.name}</legend><span className="text-xs font-bold text-ink/50">{group.minimum_selections > 0 ? `Choose ${group.minimum_selections}` : 'Optional'} · max {group.maximum_selections}</span></div><div className="mt-3 grid gap-2">{group.options.map((option) => { const checked = selected[group.id]?.includes(option.id) ?? false; return <label key={option.id} className={`choice ${checked ? 'choice-active' : ''}`}><input type={group.maximum_selections === 1 ? 'radio' : 'checkbox'} name={`group-${group.id}`} checked={checked} onChange={() => toggle(group.id, option.id, group.maximum_selections)} /><span>{option.name}</span><strong>{Number(option.price_adjustment) ? `+ ${money(option.price_adjustment)}` : 'Included'}</strong></label> })}</div></fieldset>)}
          {error && <p className="rounded-xl bg-chilli/10 px-4 py-3 text-sm font-bold text-chilli" role="alert">{error}</p>}
        </div>
        <div className="sticky bottom-0 flex items-center gap-3 border-t border-ink/10 bg-white p-4 sm:p-5"><QuantityControl value={quantity} onChange={setQuantity} disabled={busy} /><button onClick={submit} disabled={!selectionValid || busy} className="flex min-h-12 flex-1 items-center justify-between rounded-full bg-chilli px-6 font-black text-white shadow-lg shadow-chilli/20 disabled:cursor-not-allowed disabled:opacity-45"><span>{busy ? 'Adding…' : 'Add to cart'}</span><span>{money(estimatedUnit * quantity)}</span></button></div>
      </div>
    </div>
  )
}

function CartDrawer({ cart, open, busyId, onClose, onQuantity, onRemove, onCheckout }: { cart: Cart; open: boolean; busyId: number | null; onClose: () => void; onQuantity: (id: number, value: number) => void; onRemove: (id: number) => void; onCheckout: () => void }) {
  return <div className={`fixed inset-0 z-40 ${open ? '' : 'pointer-events-none'}`} aria-hidden={!open}><div onClick={onClose} className={`absolute inset-0 bg-ink/50 backdrop-blur-sm transition ${open ? 'opacity-100' : 'opacity-0'}`} /><aside className={`absolute right-0 top-0 flex h-full w-full max-w-md flex-col bg-cream shadow-2xl transition duration-300 ${open ? 'translate-x-0' : 'translate-x-full'}`}><header className="flex items-center justify-between border-b border-ink/10 p-6"><div><p className="text-xs font-black uppercase tracking-[.18em] text-chilli">Your order</p><h2 className="mt-1 text-2xl font-black">Cart · {cart.items.reduce((sum, item) => sum + item.quantity, 0)} items</h2></div><button onClick={onClose} className="grid size-10 place-items-center rounded-full bg-white hover:bg-ink hover:text-white" aria-label="Close cart"><CloseIcon /></button></header><div className="flex-1 overflow-y-auto p-5">{cart.items.length === 0 ? <div className="grid h-full place-items-center text-center"><div><div className="mx-auto grid size-20 place-items-center rounded-full bg-sun/20 text-chilli"><BagIcon className="size-9" /></div><h3 className="mt-5 text-xl font-black">Your cart is hungry</h3><p className="mt-2 text-ink/55">Add something delicious from the menu.</p><button onClick={onClose} className="mt-6 rounded-full bg-ink px-6 py-3 font-black text-white">Browse menu</button></div></div> : <div className="space-y-3">{cart.items.map((item) => <article key={item.id} className="rounded-2xl border border-ink/10 bg-white p-4"><div className="flex justify-between gap-4"><div><h3 className="font-black">{item.product_name}</h3>{item.variant_name && <p className="mt-1 text-sm text-ink/55">{item.variant_name}</p>}{item.options.length > 0 && <p className="mt-1 text-sm leading-5 text-ink/55">{item.options.map((option) => option.name).join(', ')}</p>}</div><strong className="shrink-0 text-chilli">{money(item.line_total)}</strong></div><div className="mt-4 flex items-center justify-between"><QuantityControl value={item.quantity} disabled={busyId === item.id} onChange={(value) => onQuantity(item.id, value)} /><button onClick={() => onRemove(item.id)} disabled={busyId === item.id} className="text-sm font-bold text-ink/45 underline decoration-ink/20 underline-offset-4 hover:text-chilli">Remove</button></div></article>)}</div>}</div><footer className="border-t border-ink/10 bg-white p-5"><div className="flex items-center justify-between"><span className="font-bold text-ink/60">Subtotal</span><strong className="text-2xl font-black">{money(cart.subtotal)}</strong></div><p className="mt-2 text-xs leading-5 text-ink/45">Delivery and payment details are calculated securely at checkout.</p><button onClick={onCheckout} disabled={cart.items.length === 0} className="mt-4 min-h-13 w-full rounded-full bg-chilli px-6 font-black text-white shadow-lg shadow-chilli/20 disabled:opacity-45">Continue to checkout</button></footer></aside></div>
}

function CheckoutModal({ cart, onClose, onPlaced }: { cart: Cart; onClose: () => void; onPlaced: (receipt: OrderReceipt) => void }) {
  const [options, setOptions] = useState<CheckoutOptions | null>(null)
  const [fulfillment, setFulfillment] = useState<'pickup' | 'delivery'>('pickup')
  const [zoneId, setZoneId] = useState<number | null>(null)
  const [form, setForm] = useState({ name: '', phone: '', email: '', address1: '', address2: '', area: '', city: '', notes: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => { fetchCheckoutOptions().then(setOptions).catch((reason) => setError(messageFromError(reason))) }, [])
  const selectedZone = options?.delivery_zones.find((zone) => zone.id === zoneId)
  const total = Number(cart.subtotal) + (fulfillment === 'delivery' ? Number(selectedZone?.fee ?? 0) : 0)
  const valid = form.name.trim().length >= 2 && form.phone.trim().length >= 7 && (fulfillment === 'pickup' || (zoneId && form.address1 && form.area && form.city))
  function field(name: keyof typeof form, value: string) { setForm((current) => ({ ...current, [name]: value })) }
  async function submit(event: FormEvent) { event.preventDefault(); if (!valid) return; setBusy(true); setError(''); try { onPlaced(await placeOrder({ customer_name: form.name, customer_phone: form.phone, customer_email: form.email || null, fulfillment_type: fulfillment, payment_method: 'cod', delivery_zone_id: fulfillment === 'delivery' ? zoneId : null, address_line_1: fulfillment === 'delivery' ? form.address1 : null, address_line_2: fulfillment === 'delivery' ? form.address2 || null : null, area: fulfillment === 'delivery' ? form.area : null, city: fulfillment === 'delivery' ? form.city : null, customer_notes: form.notes || null })) } catch (reason) { setError(messageFromError(reason)); setBusy(false) } }
  return <div className="fixed inset-0 z-50 grid place-items-end bg-ink/60 backdrop-blur-sm sm:place-items-center sm:p-6" role="dialog" aria-modal="true"><form onSubmit={submit} className="max-h-[95vh] w-full overflow-y-auto rounded-t-[2rem] bg-cream sm:max-w-3xl sm:rounded-[2rem]"><header className="sticky top-0 z-10 flex items-center justify-between border-b border-ink/10 bg-cream/95 px-6 py-5 backdrop-blur"><div><p className="text-xs font-black uppercase tracking-[.18em] text-chilli">Almost there</p><h2 className="mt-1 text-2xl font-black">Checkout</h2></div><button type="button" onClick={onClose} className="grid size-10 place-items-center rounded-full bg-white" aria-label="Close checkout"><CloseIcon /></button></header><div className="grid gap-7 p-6 md:grid-cols-[1fr_.8fr]"><div className="space-y-6"><fieldset><legend className="font-black">How would you like it?</legend><div className="mt-3 grid grid-cols-2 gap-3"><label className={`choice ${fulfillment === 'pickup' ? 'choice-active' : ''}`}><input type="radio" checked={fulfillment === 'pickup'} onChange={() => { setFulfillment('pickup'); setZoneId(null) }} /><span>Pickup</span></label><label className={`choice ${fulfillment === 'delivery' ? 'choice-active' : ''}`}><input type="radio" checked={fulfillment === 'delivery'} onChange={() => setFulfillment('delivery')} /><span>Delivery</span></label></div></fieldset><fieldset className="space-y-3"><legend className="font-black">Your details</legend><input className="field" placeholder="Full name" value={form.name} onChange={(event) => field('name', event.target.value)} required /><input className="field" placeholder="Phone number" value={form.phone} onChange={(event) => field('phone', event.target.value)} required /><input className="field" type="email" placeholder="Email (optional)" value={form.email} onChange={(event) => field('email', event.target.value)} /></fieldset>{fulfillment === 'delivery' && <fieldset className="space-y-3"><legend className="font-black">Delivery details</legend><select className="field" value={zoneId ?? ''} onChange={(event) => setZoneId(event.target.value ? Number(event.target.value) : null)} required><option value="">Select delivery zone</option>{options?.delivery_zones.map((zone) => <option key={zone.id} value={zone.id}>{zone.name} · {money(zone.fee)}</option>)}</select>{options && options.delivery_zones.length === 0 && <p className="text-sm font-bold text-chilli">Delivery is not configured yet. Please choose pickup.</p>}<input className="field" placeholder="Address line 1" value={form.address1} onChange={(event) => field('address1', event.target.value)} required /><input className="field" placeholder="Address line 2 (optional)" value={form.address2} onChange={(event) => field('address2', event.target.value)} /><div className="grid grid-cols-2 gap-3"><input className="field" placeholder="Area" value={form.area} onChange={(event) => field('area', event.target.value)} required /><input className="field" placeholder="City" value={form.city} onChange={(event) => field('city', event.target.value)} required /></div></fieldset>}<textarea className="field min-h-24 resize-y" placeholder="Order notes (optional)" value={form.notes} onChange={(event) => field('notes', event.target.value)} /></div><aside className="h-fit rounded-2xl bg-ink p-5 text-white"><h3 className="text-lg font-black">Order summary</h3><div className="mt-4 space-y-3 border-b border-white/15 pb-4">{cart.items.map((item) => <div key={item.id} className="flex justify-between gap-3 text-sm"><span className="text-white/70">{item.quantity} × {item.product_name}</span><strong>{money(item.line_total)}</strong></div>)}</div><div className="space-y-2 py-4 text-sm"><div className="flex justify-between text-white/65"><span>Subtotal</span><span>{money(cart.subtotal)}</span></div><div className="flex justify-between text-white/65"><span>Delivery</span><span>{fulfillment === 'pickup' ? 'Pickup' : selectedZone ? money(selectedZone.fee) : 'Select zone'}</span></div><div className="flex justify-between pt-2 text-xl font-black"><span>Total</span><span>{money(total)}</span></div></div><div className="rounded-xl bg-white/10 p-3 text-sm"><strong>Cash on delivery</strong><p className="mt-1 text-white/60">Payment is due when your order arrives or is collected.</p></div>{error && <p className="mt-4 rounded-xl bg-chilli/25 p-3 text-sm font-bold" role="alert">{error}</p>}<button disabled={!valid || busy || !options} className="mt-5 min-h-12 w-full rounded-full bg-sun px-5 font-black text-ink disabled:opacity-40">{busy ? 'Placing order…' : `Place order · ${money(total)}`}</button></aside></div></form></div>
}

function OrderConfirmation({ receipt, onClose }: { receipt: OrderReceipt; onClose: () => void }) {
  return <div className="fixed inset-0 z-50 grid place-items-center bg-ink/60 p-5 backdrop-blur-sm"><div className="w-full max-w-lg rounded-[2rem] bg-cream p-7 text-center shadow-2xl sm:p-10"><div className="mx-auto grid size-20 place-items-center rounded-full bg-sun text-4xl font-black text-ink">✓</div><p className="mt-6 text-sm font-black uppercase tracking-[.18em] text-chilli">Order received</p><h2 className="mt-2 text-3xl font-black">We’ve got it.</h2><p className="mt-3 leading-7 text-ink/60">Keep this reference and your phone number to track the order.</p><div className="mt-6 rounded-2xl border border-dashed border-ink/25 bg-white p-5"><span className="text-xs font-bold uppercase tracking-wider text-ink/45">Order reference</span><p className="mt-1 text-2xl font-black tracking-wide">{receipt.public_reference}</p></div><div className="mt-5 flex justify-between border-b border-ink/10 pb-4"><span className="font-bold text-ink/55">Total</span><strong className="text-xl">{money(receipt.total)}</strong></div><button onClick={onClose} className="mt-6 min-h-12 w-full rounded-full bg-ink px-6 font-black text-white">Back to menu</button></div></div>
}

function LoadingMenu() { return <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{Array.from({ length: 8 }).map((_, index) => <div key={index} className="h-72 animate-pulse rounded-[1.75rem] bg-white/80" />)}</div> }

export function StorefrontPage() {
  const [menu, setMenu] = useState<Menu | null>(null)
  const [cart, setCart] = useState<Cart>(emptyCart)
  const [activeCategory, setActiveCategory] = useState<number | null>(null)
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null)
  const [cartOpen, setCartOpen] = useState(false)
  const [checkoutOpen, setCheckoutOpen] = useState(false)
  const [receipt, setReceipt] = useState<OrderReceipt | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)
  const [error, setError] = useState('')

  useEffect(() => { Promise.all([fetchMenu(), loadCart()]).then(([menuData, cartData]) => { setMenu(menuData); setCart(cartData); setActiveCategory(menuData.categories[0]?.id ?? null) }).catch((reason) => setError(messageFromError(reason))) }, [])
  const categories = menu?.categories ?? []
  const visibleCategories: Category[] = activeCategory === null ? categories : categories.filter((category) => category.id === activeCategory)
  const itemCount = cart.items.reduce((sum, item) => sum + item.quantity, 0)
  const productGridRef = useRef<HTMLDivElement>(null)

  function chooseCategory(categoryId: number) {
    setActiveCategory(categoryId)
    window.setTimeout(() => productGridRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80)
  }

  async function changeQuantity(id: number, quantity: number) { setBusyId(id); try { setCart(await updateCartItem(id, quantity)) } catch (reason) { setError(messageFromError(reason)) } finally { setBusyId(null) } }
  async function remove(id: number) { setBusyId(id); try { setCart(await removeCartItem(id)) } catch (reason) { setError(messageFromError(reason)) } finally { setBusyId(null) } }

  return <main className="min-h-screen bg-cream text-ink"><header className="sticky top-0 z-30 border-b border-ink/10 bg-cream/90 backdrop-blur-xl"><div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-3 sm:px-8"><a href="#top" className="flex items-center" aria-label="CRAZZY BITES home"><img src="/crazzy-bites-logo.jpg" alt="CRAZZY BITES" className="h-14 w-auto rounded-xl object-contain shadow-sm sm:h-16" /></a><nav className="hidden items-center gap-8 text-sm font-bold md:flex"><a href="#menu" className="hover:text-chilli">Menu</a><a href="#how" className="hover:text-chilli">How it works</a></nav><button onClick={() => setCartOpen(true)} className="flex items-center gap-3 rounded-full bg-ink px-4 py-2.5 font-black text-white shadow-lg hover:bg-chilli"><BagIcon /><span className="hidden sm:inline">Your cart</span><span className="grid min-w-6 place-items-center rounded-full bg-sun px-1.5 py-0.5 text-xs text-ink">{itemCount}</span></button></div></header>
  <section id="top" className="relative overflow-hidden"><div className="hero-grid absolute inset-0 opacity-40" /><div className="relative mx-auto grid max-w-7xl items-center gap-10 px-5 py-16 sm:px-8 sm:py-20 lg:grid-cols-[1.15fr_.85fr] lg:py-24"><div><span className="inline-flex rounded-full border border-chilli/20 bg-chilli/10 px-4 py-2 text-sm font-black uppercase tracking-[.16em] text-chilli">Made fresh · Ordered easy</span><h1 className="mt-6 max-w-3xl text-5xl font-black leading-[.92] tracking-[-.065em] sm:text-7xl lg:text-8xl">Big flavour.<br/><span className="text-chilli">Zero fuss.</span></h1><p className="mt-6 max-w-xl text-lg leading-8 text-ink/65">Explore the live menu, make every bite your own, and build your order in a few satisfying taps.</p><a href="#menu" className="mt-8 inline-flex min-h-13 items-center rounded-full bg-chilli px-7 font-black text-white shadow-xl shadow-chilli/20 transition hover:-translate-y-0.5">Explore the menu</a></div><div className="relative mx-auto w-full max-w-md"><img src="/crazzy-bites-front.jpg" alt="CRAZZY BITES pizza, burger, fries and drink artwork" className="aspect-square w-full rounded-[2.5rem] object-cover shadow-[0_30px_90px_rgba(237,168,47,.28)]" /><div className="absolute left-3 top-1/4 rounded-full bg-white px-4 py-3 font-black shadow-xl">Fresh</div><div className="absolute bottom-8 right-3 rounded-full bg-chilli px-4 py-3 font-black text-white shadow-xl">Fast</div></div></div></section>
  <section id="menu" className="mx-auto max-w-7xl px-5 py-14 sm:px-8 lg:py-20"><div className="text-center"><p className="text-sm font-black uppercase tracking-[.2em] text-chilli">What are you craving?</p><h2 className="mt-2 text-4xl font-black tracking-[-.045em] sm:text-5xl">Tap a category to begin</h2><p className="mx-auto mt-3 max-w-xl text-ink/60">Big choices first. The matching menu appears right below.</p></div>{categories.length > 0 && <div className="mt-9 grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-5 lg:grid-cols-4">{categories.map((category) => { const visual = categoryVisual(category); const active = activeCategory === category.id; const ownImage = category.products.find((product) => product.images[0])?.images[0]; const matchingImage = categories.flatMap((item) => item.products).find((product) => category.products.some((candidate) => candidate.name === product.name) && product.images[0])?.images[0]; const coverImage = ownImage ?? matchingImage ?? (visual.cover ? { url: visual.cover, alt_text: `${category.name} category photo` } : undefined); return <button key={category.id} onClick={() => chooseCategory(category.id)} aria-pressed={active} className={`group relative min-h-48 overflow-hidden rounded-[2rem] bg-gradient-to-br text-left text-white shadow-[0_16px_35px_rgba(100,54,8,.18)] transition duration-300 ${visual.accent} ${active ? '-translate-y-1 ring-4 ring-ink ring-offset-4 ring-offset-cream' : 'hover:-translate-y-1 hover:shadow-[0_24px_45px_rgba(100,54,8,.26)]'}`}>{coverImage ? <img src={coverImage.url} alt={coverImage.alt_text} className="absolute inset-0 size-full object-cover transition duration-500 group-hover:scale-105"/> : <img src="/crazzy-bites-banner.jpg" alt="CRAZZY BITES menu artwork" className="absolute inset-0 size-full object-cover opacity-55 mix-blend-multiply transition duration-500 group-hover:scale-105"/>}<span className="absolute inset-0 bg-gradient-to-t from-ink/95 via-ink/25 to-transparent"/><span className="absolute inset-x-0 bottom-0 p-5"><span className="block text-2xl font-black tracking-tight">{category.name}</span><span className="mt-1 flex items-center justify-between text-sm font-bold text-white/85"><span>{visual.label}</span><span>{category.products.length} items →</span></span></span></button> })}</div>}<div ref={productGridRef} className="scroll-mt-28 pt-16"><div className="flex items-end justify-between gap-5"><div><p className="text-sm font-black uppercase tracking-[.18em] text-chilli">Now serving</p><h2 className="mt-2 text-3xl font-black tracking-[-.04em] sm:text-4xl">{visibleCategories[0]?.name ?? 'The menu'}</h2></div><span className="hidden rounded-full bg-white/70 px-4 py-2 text-sm font-black text-ink/60 shadow-sm sm:inline">Freshly prepared</span></div>
  {error && <div className="mt-8 flex items-center justify-between gap-4 rounded-2xl border border-chilli/20 bg-chilli/10 p-4 text-sm font-bold text-chilli" role="alert"><span>{error}</span><button onClick={() => location.reload()} className="rounded-full bg-white px-4 py-2 text-ink">Retry</button></div>}
  <div className="mt-8">{!menu && !error ? <LoadingMenu /> : categories.length === 0 ? <div className="rounded-[2rem] border border-dashed border-ink/20 bg-white/50 px-6 py-20 text-center"><span className="text-5xl">✦</span><h3 className="mt-5 text-2xl font-black">The menu is being prepared</h3><p className="mx-auto mt-2 max-w-md leading-7 text-ink/55">Fresh items will appear here as soon as the restaurant publishes them.</p></div> : visibleCategories.map((category) => <div key={category.id}><div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{category.products.map((product) => <ProductCard key={product.id} product={product} onSelect={() => setSelectedProduct(product)} />)}</div>{category.products.length === 0 && <p className="rounded-2xl bg-white p-8 text-center text-ink/55">No available items in this category right now.</p>}</div>)}</div></div></section>
  <section id="how" className="bg-ink text-white"><div className="mx-auto grid max-w-7xl gap-10 px-5 py-16 sm:px-8 lg:grid-cols-3 lg:py-20"><div><span className="text-sm font-black uppercase tracking-[.18em] text-sun">Pick</span><h3 className="mt-3 text-2xl font-black">Find your favourite</h3><p className="mt-3 leading-7 text-white/60">Browse only the items currently available from the live menu.</p></div><div><span className="text-sm font-black uppercase tracking-[.18em] text-sun">Personalize</span><h3 className="mt-3 text-2xl font-black">Make it your own</h3><p className="mt-3 leading-7 text-white/60">Choose available sizes and extras with every rule checked securely.</p></div><div><span className="text-sm font-black uppercase tracking-[.18em] text-sun">Review</span><h3 className="mt-3 text-2xl font-black">Know your total</h3><p className="mt-3 leading-7 text-white/60">Prices and totals come directly from the restaurant, never from the browser.</p></div></div></section>
  <footer className="border-t border-ink/10 px-5 py-8 text-center text-sm font-bold text-ink/45">CRAZZY BITES · Fresh food, built your way.</footer>
  {selectedProduct && <ProductModal product={selectedProduct} onClose={() => setSelectedProduct(null)} onAdded={(nextCart) => { setCart(nextCart); setSelectedProduct(null); setCartOpen(true) }} />}
  <CartDrawer cart={cart} open={cartOpen} busyId={busyId} onClose={() => setCartOpen(false)} onQuantity={changeQuantity} onRemove={remove} onCheckout={() => { setCartOpen(false); setCheckoutOpen(true) }} />
  {checkoutOpen && <CheckoutModal cart={cart} onClose={() => setCheckoutOpen(false)} onPlaced={(order) => { setCheckoutOpen(false); setReceipt(order); setCart(emptyCart) }} />}
  {receipt && <OrderConfirmation receipt={receipt} onClose={() => setReceipt(null)} />}
  </main>
}
