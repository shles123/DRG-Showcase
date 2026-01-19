"use client"
import { motion } from "framer-motion"

export const GraphSymbol = () => {
    const nodes = [
        { cx: 138, cy: 615, r: 137, duration: 8 },
        { cx: 417.75, cy: 143.25, r: 142.5, duration: 9.5 },
        { cx: 710.25, cy: 602.25, r: 150, duration: 10 },
    ]

    const calculateEdgePath = (x1: number, y1: number, r1: number, x2: number, y2: number, r2: number) => {
        // Calculate angle between centers
        const dx = x2 - x1
        const dy = y2 - y1
        const distance = Math.sqrt(dx * dx + dy * dy)

        // Calculate start point (on edge of first circle)
        const startX = x1 + (dx / distance) * r1
        const startY = y1 + (dy / distance) * r1

        // Calculate end point (on edge of second circle)
        const endX = x2 - (dx / distance) * r2
        const endY = y2 - (dy / distance) * r2

        return `M${startX} ${startY}L${endX} ${endY}`
    }

    // Calculate edges between nodes: bottom-left to top, top to bottom-right, bottom-left to bottom-right
    const edges = [
        calculateEdgePath(nodes[0].cx, nodes[0].cy, nodes[0].r, nodes[1].cx, nodes[1].cy, nodes[1].r),
        calculateEdgePath(nodes[1].cx, nodes[1].cy, nodes[1].r, nodes[2].cx, nodes[2].cy, nodes[2].r),
        calculateEdgePath(nodes[0].cx, nodes[0].cy, nodes[0].r, nodes[2].cx, nodes[2].cy, nodes[2].r),
    ]

    const CometCircle = ({
        cx,
        cy,
        r,
        duration,
        index,
    }: {
        cx: number
        cy: number
        r: number
        duration: number
        index: number
    }) => {
        // Calculate circumference for proper dash animation
        const circumference = 2 * Math.PI * r
        const dashLength = circumference * 0.15 // Comet takes up 15% of circle

        return (
            <g>
                {/* Background dim circle */}
                <circle cx={cx} cy={cy} r={r} stroke="#222" strokeWidth="2.5" fill="none" strokeDasharray="2 2" />

                {/* Animated comet stroke */}
                <motion.circle
                    cx={cx}
                    cy={cy}
                    r={r}
                    stroke={`url(#cometGrad${index})`}
                    strokeWidth="2.5"
                    fill="none"
                    strokeLinecap="round"
                    strokeDasharray={`${dashLength} ${circumference - dashLength}`}
                    initial={{ strokeDashoffset: 0 }}
                    animate={{ strokeDashoffset: -circumference }}
                    transition={{
                        duration,
                        repeat: Number.POSITIVE_INFINITY,
                        ease: "linear",
                    }}
                    filter="url(#glow)"
                />

                {/* Gradient definition for this comet */}
                <defs>
                    <linearGradient id={`cometGrad${index}`}>
                        <stop offset="0%" stopColor="white" stopOpacity="0" />
                        <stop offset="70%" stopColor="white" stopOpacity="0.8" />
                        <stop offset="100%" stopColor="white" stopOpacity="1" />
                    </linearGradient>
                </defs>
            </g>
        )
    }

    return (
        <div className="relative w-full h-full flex items-center justify-center bg-dark-blue p-10">
            <svg width="700" height="700" viewBox="0 0 861 753" fill="none" className="w-full max-w-4xl overflow-visible">
                <defs>
                    {/* Glow filter for comet effect */}
                    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                        <feGaussianBlur stdDeviation="2" result="blur" />
                        <feComposite in="SourceGraphic" in2="blur" operator="over" />
                    </filter>
                </defs>

                {/* Static connecting edges */}
                {edges.map((path, index) => (
                    <path key={`edge-${index}`} d={path} stroke="#333" strokeWidth="2.5" strokeDasharray="2 2" />
                ))}

                {/* Animated comets on circles */}
                {nodes.map((node, index) => (
                    <CometCircle key={`comet-${index}`} {...node} index={index} />
                ))}
            </svg>
        </div>
    )
}
