import "./global.css"
import { Navbar } from "@/components/navbar"
import { Providers } from "@/components/providers"
import type { Metadata } from "next"

export const metadata: Metadata = {
    title: "DRG",
    description: "Digital Resilience Group - Resilience Through Innovation",
    icons: {
        icon: "/logo_blue.svg",
        shortcut: "/logo_blue.svg",
        apple: "/logo_blue.svg",
    },
}
export default function Layout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="en">
            <body className={`antialiased`}>
                <Providers>
                    <Navbar />
                    {children}
                </Providers>
            </body>
        </html>
    )
}