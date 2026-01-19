"use client"

import { useSession } from "next-auth/react"
import { useRouter } from "next/navigation"
import { useEffect } from "react"
import { Loader2, Construction } from "lucide-react"

export default function TracesPage() {
    const { status } = useSession()
    const router = useRouter()

    // Redirect if not authenticated
    useEffect(() => {
        if (status === "unauthenticated") {
            router.push("/")
        }
    }, [status, router])

    if (status === "loading") {
        return (
            <div className="min-h-screen bg-black flex items-center justify-center">
                <Loader2 className="h-8 w-8 animate-spin text-gray-400" />
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-black text-white">
            <main className="max-w-5xl mx-auto px-4 py-8">
                <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-4">
                    <Construction className="h-16 w-16 text-gray-500" />
                    <h1 className="text-3xl font-bold">Traces</h1>
                    <p className="text-gray-400 text-center max-w-md">
                        This page is under construction. It will display workflow traces and debugging information.
                    </p>
                </div>
            </main>
        </div>
    )
}
