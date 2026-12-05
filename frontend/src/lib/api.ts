import axios from 'axios'

import type { Cart, CheckoutOptions, Menu, OrderReceipt } from '../types/store'
import type { DeliveryZone, OperatingHour, Owner, OwnerMenu, OwnerOperations, OwnerOrderDetail, OwnerOrderList, OwnerPayment, OwnerProduct, OwnerSummary } from '../types/owner'

const api = axios.create({ baseURL: '/api/v1', withCredentials: true })

function cookie(name: string) {
  const value = document.cookie
    .split('; ')
    .find((entry) => entry.startsWith(`${name}=`))
    ?.split('=')
    .slice(1)
    .join('=')
  return value ? decodeURIComponent(value) : ''
}

function csrfHeaders() {
  return { 'X-CSRF-Token': cookie('cb_csrf') }
}

export async function fetchMenu() {
  return (await api.get<Menu>('/menu')).data
}

export async function loadCart() {
  try {
    return (await api.get<Cart>('/cart')).data
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      return (await api.post<Cart>('/cart/session')).data
    }
    throw error
  }
}

export async function addCartItem(payload: {
  product_id: number
  variant_id: number | null
  option_ids: number[]
  quantity: number
}) {
  return (await api.post<Cart>('/cart/items', payload, { headers: csrfHeaders() })).data
}

export async function updateCartItem(itemId: number, quantity: number) {
  return (
    await api.patch<Cart>(
      `/cart/items/${itemId}`,
      { quantity },
      { headers: csrfHeaders() },
    )
  ).data
}

export async function removeCartItem(itemId: number) {
  await api.delete(`/cart/items/${itemId}`, { headers: csrfHeaders() })
  return loadCart()
}

export async function fetchCheckoutOptions() {
  return (await api.get<CheckoutOptions>('/checkout/options')).data
}

export async function placeOrder(payload: {
  customer_name: string
  customer_phone: string
  customer_email: string | null
  fulfillment_type: 'pickup' | 'delivery'
  payment_method: 'cod'
  delivery_zone_id: number | null
  address_line_1: string | null
  address_line_2: string | null
  area: string | null
  city: string | null
  customer_notes: string | null
}) {
  const idempotencyKey = crypto.randomUUID()
  return (
    await api.post<OrderReceipt>('/orders', payload, {
      headers: { ...csrfHeaders(), 'Idempotency-Key': idempotencyKey },
    })
  ).data
}

export function messageFromError(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
  }
  return 'Something went wrong. Please try again.'
}

export async function ownerMe() {
  return (await api.get<Owner>('/owner/auth/me')).data
}

export async function ownerLogin(email: string, password: string) {
  return (await api.post<{ challenge_id: number; expires_in_seconds: number }>('/owner/auth/login', { email, password })).data
}

export async function ownerVerify(challengeId: number, code: string) {
  return (await api.post<Owner>('/owner/auth/verify', { challenge_id: challengeId, code })).data
}

export async function ownerLogout() {
  await api.post('/owner/auth/logout', undefined, { headers: csrfHeaders() })
}

export async function fetchOwnerSummary() {
  return (await api.get<OwnerSummary>('/owner/dashboard/summary')).data
}

export async function fetchOwnerOrders(status?: string) {
  return (await api.get<OwnerOrderList>('/owner/orders', { params: status ? { status } : {} })).data
}

export async function fetchOwnerOrder(orderId: number) {
  return (await api.get<OwnerOrderDetail>(`/owner/orders/${orderId}`)).data
}

export async function changeOwnerOrderStatus(orderId: number, status: string) {
  return (
    await api.patch<OwnerOrderDetail>(
      `/owner/orders/${orderId}/status`,
      { status },
      { headers: csrfHeaders() },
    )
  ).data
}

export async function fetchOwnerMenu() {
  return (await api.get<OwnerMenu>('/owner/menu')).data
}

export async function createOwnerCategory(payload: { name: string; display_order: number; is_active: boolean }) {
  await api.post('/owner/menu/categories', payload, { headers: csrfHeaders() })
}

export async function updateOwnerCategory(categoryId: number, payload: Record<string, unknown>) {
  await api.patch(`/owner/menu/categories/${categoryId}`, payload, { headers: csrfHeaders() })
}

export async function saveOwnerProduct(productId: number | null, payload: Record<string, unknown>) {
  const config = { headers: csrfHeaders() }
  return productId
    ? (await api.patch<OwnerProduct>(`/owner/menu/products/${productId}`, payload, config)).data
    : (await api.post<OwnerProduct>('/owner/menu/products', payload, config)).data
}

export async function saveOwnerModifierGroup(groupId: number | null, payload: Record<string, unknown>) {
  const config = { headers: csrfHeaders() }
  if (groupId) await api.put(`/owner/menu/modifier-groups/${groupId}`, payload, config)
  else await api.post('/owner/menu/modifier-groups', payload, config)
}

export async function uploadOwnerProductImage(productId: number, image: File, altText: string) {
  const body = new FormData()
  body.append('image', image)
  body.append('alt_text', altText)
  await api.post(`/owner/menu/products/${productId}/images`, body, { headers: csrfHeaders() })
}

export async function ownerReauthenticate(password: string) {
  await api.post('/owner/auth/reauthenticate', { password }, { headers: csrfHeaders() })
}

export function requiresFreshAuthentication(error: unknown) {
  return axios.isAxiosError(error)
    && error.response?.status === 403
    && error.response?.data?.detail === 'Fresh reauthentication required'
}

export async function fetchOwnerPayments(status?: string) {
  return (await api.get<OwnerPayment[]>('/owner/payments', { params: status ? { status } : {} })).data
}

export async function updateOwnerPayment(paymentId: number, status: string, rejectionReason?: string) {
  return (await api.patch<OwnerPayment>(`/owner/payments/${paymentId}`, { status, rejection_reason: rejectionReason ?? null }, { headers: csrfHeaders() })).data
}

export function ownerPaymentProofUrl(paymentId: number) {
  return `/api/v1/owner/payments/${paymentId}/proof`
}

export async function fetchOwnerOperations() {
  return (await api.get<OwnerOperations>('/owner/settings/operations')).data
}

export async function saveOwnerDeliveryZone(zoneId: number | null, payload: Omit<DeliveryZone, 'id'>) {
  const config = { headers: csrfHeaders() }
  if (zoneId) await api.put(`/owner/settings/delivery-zones/${zoneId}`, payload, config)
  else await api.post('/owner/settings/delivery-zones', payload, config)
}

export async function saveOwnerOperatingHours(days: Array<Omit<OperatingHour, 'id'>>) {
  await api.put('/owner/settings/operating-hours', { days }, { headers: csrfHeaders() })
}
