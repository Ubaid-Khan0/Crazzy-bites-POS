export type ModifierOption = {
  id: number
  name: string
  price_adjustment: string
}

export type ModifierGroup = {
  id: number
  name: string
  minimum_selections: number
  maximum_selections: number
  options: ModifierOption[]
}

export type ProductVariant = {
  id: number
  name: string
  price_adjustment: string
}

export type Product = {
  id: number
  name: string
  slug: string
  description: string | null
  base_price: string
  is_featured: boolean
  images: Array<{ id: number; alt_text: string; url: string }>
  variants: ProductVariant[]
  modifier_groups: ModifierGroup[]
}

export type Category = {
  id: number
  name: string
  slug: string
  products: Product[]
}

export type Menu = { categories: Category[] }

export type CartOption = ModifierOption & { group_name: string }

export type CartItem = {
  id: number
  product_id: number
  product_name: string
  variant_id: number | null
  variant_name: string | null
  quantity: number
  unit_price: string
  line_total: string
  options: CartOption[]
}

export type Cart = {
  id: number
  items: CartItem[]
  subtotal: string
}

export type DeliveryZone = { id: number; name: string; fee: string }

export type CheckoutOptions = {
  delivery_zones: DeliveryZone[]
  payment_methods: string[]
}

export type OrderReceipt = {
  public_reference: string
  order_status: string
  payment_status: string
  fulfillment_type: string
  subtotal: string
  delivery_fee: string
  total: string
}
