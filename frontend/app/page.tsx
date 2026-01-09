import { GraphSymbol } from "@/components/graphSymbol"
import { ContactForm } from "@/components/contact"
import { TeamSection } from "@/components/team"

export default function Home() {
    return (
        <main id="home" className="bg-black text-white relative selection:bg-gray-800">
            {/* Hero Section */}
            <section className="flex min-h-[calc(100vh-(--spacing(16)))] flex-col items-center justify-center px-4 relative overflow-hidden">
                <div className="max-w-3xl text-center relative z-10">
                    {/* Label */}
                    <p className="text-sm tracking-widest text-gray-400 uppercase mb-12">Digital Resilience Group</p>

                    {/* Main Heading */}
                    <h1 className="font-serif font-bold md:text-8xl text-2xl leading-tight mb-8 text-white text-balance">
                        Resilience
                        <br />
                        Through
                        <br />
                        Innovation
                    </h1>

                    {/* Subheading */}
                    <p className="text-lg text-gray-400 leading-relaxed max-w-2xl mx-auto text-balance">
                        Strengthening the human capacity for critical thinking and empathy through AI-driven developmental psychology.
                    </p>
                </div>
                <div className="absolute z-0 opacity-85" >
                    <GraphSymbol />
                </div>
            </section>

            <section id="mission" className="py-24 px-4 relative z-10">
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
            <section id="contact-form" className="py-24 px-4 relative z-10">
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
