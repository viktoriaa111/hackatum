import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = { title: 'VIP Practice', icons: { icon: '/branding/vip-logo.svg', apple: '/branding/vip-icon-v3.png' }, description: 'A virtual patient interview practice demo for medical students.' };
export default function RootLayout({ children }: Readonly<{children: React.ReactNode}>) { return <html lang="en"><body>{children}</body></html>; }
