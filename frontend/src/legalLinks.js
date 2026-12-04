const httpsLink = value => typeof value === 'string' && value.startsWith('https://') ? value : ''

export const termsUrl = httpsLink(import.meta.env.VITE_TERMS_URL)
export const privacyUrl = httpsLink(import.meta.env.VITE_PRIVACY_URL)
export const salesDisclosureUrl = httpsLink(import.meta.env.VITE_SALES_DISCLOSURE_URL)
