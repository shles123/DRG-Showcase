"use client"

import { GraphSymbol } from "@/components/graphSymbol"
import { ChevronDown } from "lucide-react"
import { ContactForm } from "@/components/contact"
import { TeamSection } from "@/components/team"
import { useEffect, useState } from "react"

export default function Home() {
    const [isScrolled, setIsScrolled] = useState(false)

    useEffect(() => {
        const handleScroll = () => {
            setIsScrolled(window.scrollY > 20)
        }
        window.addEventListener("scroll", handleScroll)
        return () => window.removeEventListener("scroll", handleScroll)
    }, [])

    return (
        <main id="home" className="bg-brand-blue text-white relative selection:bg-gray-800">
            {/* Hero Section */}
            <section className="flex min-h-[calc(100vh-64px)] flex-col items-center justify-center px-4 relative overflow-hidden py-20">
                <div className="max-w-3xl text-center relative z-10 flex flex-col items-center">
                    {/* Label */}
                    <p className="text-xs md:text-sm tracking-[0.3em] text-gray-400 uppercase mb-20 md:mb-12">Digital Resilience Group</p>

                    {/* Main Heading */}
                    <h1 className="font-serif font-bold text-6xl md:text-7xl leading-[1.1] md:leading-tight mb-30 md:mb-8 text-white text-balance">
                        Resilience
                        <br />
                        Through
                        <br />
                        Innovation
                    </h1>

                    {/* Subheading */}
                    <p className="text-lg md:text-xl text-gray-400 leading-relaxed max-w-xl mx-auto text-balance -mt-4 md:mt-0">
                        Strengthening the human capacity for critical thinking and empathy through AI-driven developmental psychology.
                    </p>
                </div>

                {/* Background Icon */}
                <div className="absolute inset-0 flex items-center justify-center z-0 opacity-50 md:opacity-85 pointer-events-none" >
                    <div className="md:scale-100 -translate-y-20 md:translate-y-0">
                        <GraphSymbol />
                    </div>
                </div>

                {/* Scroll Indicator */}
                <div
                    onClick={() => {
                        document.getElementById('mission')?.scrollIntoView({ behavior: 'smooth' });
                    }}
                    className={`absolute bottom-7 z-20 animate-bounce-slow transition-opacity duration-300 cursor-pointer ${isScrolled ? "opacity-0 pointer-events-none" : "opacity-100"}`}
                >
                    <ChevronDown className="w-6 h-6 text-gray-500 opacity-50" />
                </div>
            </section>

            <section id="mission" className="py-36 px-4 relative z-10 scroll-mt-20">
                <div className="max-w-4xl mx-auto">
                    <h2 className="text-sm tracking-widest text-gray-400 uppercase mb-8 text-center">Our Mission</h2>

                    {/* Option 1: The "Clear & Direct" */}
                    <p className="text-xl md:text-2xl text-gray-300 leading-relaxed text-center text-pretty">
                        Digital Resilience Group (DRG) is a nonprofit building AI-powered tools to counter extremism and
                        polarization at their root. By combining advanced agentic solutions with developmental psychology, we
                        strengthen the critical thinking and empathy needed to resist manipulation and heal societal divisions.
                    </p>
                </div>
            </section>



            <TeamSection id="our-team" />

            {/* Contact Section */}
            <section id="contact-form" className="pt-24 pb-15 px-4 relative z-10">
                <div className="max-w-4xl mx-auto">
                    <h2 className="font-slab text-4xl md:text-5xl text-center mb-4 text-white">Get in Touch</h2>
                    <p className="text-gray-400 text-center mb-16 max-w-xl mx-auto">
                        Ready to strengthen your security posture? Reach out to our team of experts.
                    </p>
                    <ContactForm />
                </div>
            </section>
        </main >
    )
}
