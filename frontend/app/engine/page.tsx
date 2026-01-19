"use client"

import { useState, useRef, useEffect } from "react"
import { useSession } from "next-auth/react"
import { useRouter } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Play, Loader2, CheckCircle, XCircle } from "lucide-react"

type RunStatus = "idle" | "running" | "success" | "error"

interface RunResult {
    status: string
    run_id?: string
    response?: string | object
    message?: string
}

export default function EnginePage() {
    const { status } = useSession()
    const router = useRouter()

    const [inputText, setInputText] = useState("")
    const [logs, setLogs] = useState<string[]>([])
    const [runStatus, setRunStatus] = useState<RunStatus>("idle")
    const [result, setResult] = useState<RunResult | null>(null)

    const logsEndRef = useRef<HTMLDivElement>(null)
    const textareaRef = useRef<HTMLTextAreaElement>(null)

    // Redirect if not authenticated
    useEffect(() => {
        if (status === "unauthenticated") {
            router.push("/")
        }
    }, [status, router])

    // Auto-scroll logs to bottom
    useEffect(() => {
        logsEndRef.current?.scrollIntoView({ behavior: "smooth" })
    }, [logs])

    const handleSubmit = async () => {
        if (!inputText.trim() || runStatus === "running") return

        setLogs([])
        setResult(null)
        setRunStatus("running")

        try {
            const response = await fetch("/api/engine/run", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ input_text: inputText }),
            })

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`)
            }

            const reader = response.body?.getReader()
            if (!reader) {
                throw new Error("No response body")
            }

            const decoder = new TextDecoder()
            let buffer = ""

            while (true) {
                const { done, value } = await reader.read()
                if (done) break

                buffer += decoder.decode(value, { stream: true })

                // Parse SSE events
                const lines = buffer.split("\n")
                buffer = lines.pop() || "" // Keep incomplete line in buffer

                for (const line of lines) {
                    if (line.startsWith("data:")) {
                        const data = line.slice(5).trim()
                        if (data) {
                            try {
                                // Try to parse as JSON (for result/error events)
                                const parsed = JSON.parse(data)
                                if (parsed.status === "success" || parsed.status === "error") {
                                    setResult(parsed)
                                    setRunStatus(parsed.status === "success" ? "success" : "error")
                                }
                            } catch {
                                // Plain text log line
                                setLogs(prev => [...prev, data])
                            }
                        }
                    } else if (line.startsWith("event:")) {
                        // Handle event types if needed
                        const eventType = line.slice(6).trim()
                        if (eventType === "result" || eventType === "error") {
                            // Next data line will contain the result
                        }
                    }
                }
            }
        } catch (error) {
            console.error("Engine run error:", error)
            setResult({
                status: "error",
                message: error instanceof Error ? error.message : "An error occurred"
            })
            setRunStatus("error")
        }
    }

    if (status === "loading") {
        return (
            <div className="min-h-screen bg-black flex items-center justify-center">
                <Loader2 className="h-8 w-8 animate-spin text-gray-400" />
            </div>
        )
    }

    return (
        <div className="min-h-screen bg-dark-blue text-white">

            <main className="max-w-5xl mx-auto px-4 py-8">
                <div className="space-y-6">
                    {/* Header */}
                    <div>
                        <h1 className="text-3xl font-bold mb-2">DRG Engine</h1>
                        <p className="text-gray-400">
                            Enter social media post to analyze and generate counter responses.
                        </p>
                    </div>

                    {/* Input Section */}
                    <div className="space-y-4">
                        <label className="block text-sm font-medium text-gray-300">
                            Input Text
                        </label>
                        <textarea
                            ref={textareaRef}
                            value={inputText}
                            onChange={(e) => setInputText(e.target.value)}
                            placeholder="Enter the text to analyze..."
                            className="w-full h-32 px-4 py-3 bg-gray-900 border border-gray-800 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-gray-700 focus:border-transparent resize-none"
                            disabled={runStatus === "running"}
                        />
                        <Button
                            onClick={handleSubmit}
                            disabled={!inputText.trim() || runStatus === "running"}
                            className="flex items-center gap-2"
                        >
                            {runStatus === "running" ? (
                                <>
                                    <Loader2 className="h-4 w-4 animate-spin" />
                                    Running...
                                </>
                            ) : (
                                <>
                                    <Play className="h-4 w-4" />
                                    Run Engine
                                </>
                            )}
                        </Button>
                    </div>

                    {/* Logs Section */}
                    {(logs.length > 0 || runStatus === "running") && (
                        <div className="space-y-2">
                            <div className="flex items-center justify-between">
                                <label className="block text-sm font-medium text-gray-300">
                                    Execution Logs
                                </label>
                                {runStatus === "running" && (
                                    <span className="flex items-center gap-2 text-sm text-yellow-400">
                                        <Loader2 className="h-3 w-3 animate-spin" />
                                        Processing...
                                    </span>
                                )}
                            </div>
                            <div className="bg-gray-950 border border-gray-800 rounded-lg p-4 h-80 overflow-auto font-mono text-sm">
                                {logs.length === 0 ? (
                                    <div className="text-gray-500 animate-pulse">
                                        Waiting for logs...
                                    </div>
                                ) : (
                                    logs.map((log, index) => (
                                        <div
                                            key={index}
                                            className="text-gray-300 whitespace-pre-wrap break-all leading-relaxed"
                                        >
                                            {log}
                                        </div>
                                    ))
                                )}
                                <div ref={logsEndRef} />
                            </div>
                        </div>
                    )}

                    {/* Result Section */}
                    {result && (
                        <div className="space-y-2">
                            <div className="flex items-center gap-2">
                                <label className="block text-sm font-medium text-gray-300">
                                    Result
                                </label>
                                {result.status === "success" ? (
                                    <CheckCircle className="h-4 w-4 text-green-400" />
                                ) : (
                                    <XCircle className="h-4 w-4 text-red-400" />
                                )}
                            </div>
                            <div className={`p-4 rounded-lg border ${result.status === "success"
                                ? "bg-green-950/30 border-green-800"
                                : "bg-red-950/30 border-red-800"
                                }`}>
                                {result.status === "success" ? (
                                    <div className="space-y-2">
                                        {result.run_id && (
                                            <p className="text-sm text-gray-400">
                                                Run ID: <code className="text-gray-300">{result.run_id}</code>
                                            </p>
                                        )}
                                        <div className="text-white">
                                            {typeof result.response === "object"
                                                ? JSON.stringify(result.response, null, 2)
                                                : result.response
                                            }
                                        </div>
                                    </div>
                                ) : (
                                    <div className="text-red-300">
                                        {result.message || "An error occurred. Check the Traces page for details."}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}
                </div>
            </main>
        </div>
    )
}
