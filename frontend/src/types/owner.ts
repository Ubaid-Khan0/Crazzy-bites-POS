export type Owner = { id: number; email: string }

export type OwnerSummary = {
  pending_orders: number
  active_orders: number
  unpaid_orders: number
  completed_today: number
}

export type OwnerOrder = {
  id: number
  public_reference: string
  customer_name: string
  customer_phone: string
  fulfillment_type: string
  order_status: string
  payment_status: string
  total: string
  created_at: string
}

export type OwnerOrderDetail = OwnerOrder & {
  customer_email: string | null
  address_line_1: string | null
  address_line_2: string | null
  area: string | null
  city: string | null
  customer_notes: string | null
  subtotal: string
  delivery_fee: string
  items: Array<{
    product_name: string
    variant_name: string | null
    quantity: number
    unit_price: string
    line_total: string
    options: Array<{ group_name: string; option_name: string; price_adjustment: string }>
  }>
}

export type OwnerOrderList = { items: OwnerOrder[]; total: number }

export type OwnerCategory = {
  id: number; name: string; slug: string; display_order: number; is_active: boolean
}
export type OwnerModifierOption = {
  id: number; name: string; price_adjustment: string; display_order: number; is_available: boolean
}
export type OwnerModifierGroup = {
  id: number; name: string; minimum_selections: number; maximum_selections: number; options: OwnerModifierOption[]
}
export type OwnerProduct = {
  id: number; category_id: number; name: string; slug: string; description: string | null
  base_price: string; display_order: number; is_featured: boolean; is_available: boolean
  variants: OwnerModifierOption[]; modifier_groups: OwnerModifierGroup[]
  images: Array<{ id: number; alt_text: string; url: string }>
}
export type OwnerMenu = {
  categories: OwnerCategory[]; products: OwnerProduct[]; modifier_groups: OwnerModifierGroup[]
}

export type OwnerPayment = {
  id: number; order_id: number; order_reference: string; customer_name: string
  method: string; status: string; amount: string; rejection_reason: string | null
  has_proof: boolean; created_at: string
}
export type DeliveryZone = {
  id: number; name: string; minimum_distance_km: string; maximum_distance_km: string
  fee: string; is_active: boolean
}
export type OperatingHour = {
  id: number; weekday: number; opens_at: string | null; closes_at: string | null; is_closed: boolean
}
export type OwnerOperations = { delivery_zones: DeliveryZone[]; operating_hours: OperatingHour[] }
