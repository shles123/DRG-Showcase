import "./global.css"
import { Navbar } from "@/components/navbar"

export default function Layout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="en">
            <body className={`antialiased`}>
                <Navbar />
                {children}
            </body>
        </html>
    )
}