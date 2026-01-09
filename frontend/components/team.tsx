"use client"

import Image from "next/image"
import { Card, CardContent } from "./ui/card"

const teamMembers = [
    {
        name: "Jack Kessel",
        role: "The Man",
        bio: "15+ years of being the man",
        image: "/images/jack_kessel.jpg",
    },
    {
        name: "Jack Kessel",
        role: "The Man",
        bio: "15+ years of being the man",
        image: "/images/jack_kessel.jpg",
    },
    {
        name: "Jack Kessel",
        role: "The Man",
        bio: "15+ years of being the man",
        image: "/images/jack_kessel.jpg",
    },
    {
        name: "Jack Kessel",
        role: "The Man",
        bio: "15+ years of being the man",
        image: "/images/jack_kessel.jpg",
    }
]

// export function TeamSection({ id }: { id: string }) {
//     return (
//         <section id={id} className="flex min-h-screen flex-col items-center justify-center bg-black text-white px-4 py-20">
//             <div className="max-w-6xl w-full">
//                 {/* Header */}
//                 <div className="text-center mb-20">
//                     <p className="text-sm tracking-widest text-gray-400 uppercase mb-6">Our Team</p>
//                     <h1 className="font-serif text-5xl md:text-7xl font-light leading-tight text-white mb-8 text-balance">
//                         Meet The Experts
//                         <br />
//                         Behind Your Security
//                     </h1>
//                     <p className="text-lg text-gray-400 leading-relaxed max-w-2xl mx-auto text-balance">
//                         A diverse team of security professionals dedicated to protecting your digital infrastructure with
//                         cutting-edge expertise and proven methodologies.
//                     </p>
//                 </div>

//                 {/* Team Grid */}
//                 <div className="grid grid-cols-1 md:grid-cols-2 gap-8 md:gap-12">
//                     {teamMembers.map((member, index) => (
//                         <Card
//                             key={index}
//                             className="bg-transparent border-gray-800 hover:border-gray-700 transition-colors duration-300 group overflow-hidden"
//                         >
//                             <CardContent className="p-0">
//                                 {/* Image */}
//                                 <div className="relative aspect-square overflow-hidden bg-gray-900">
//                                     <Image
//                                         src={member.image || "/placeholder.svg"}
//                                         alt={member.name}
//                                         fill
//                                         className="object-cover grayscale group-hover:grayscale-0 transition-all duration-500"
//                                     />
//                                 </div>

//                                 {/* Content */}
//                                 <div className="p-8">
//                                     <p className="text-xs tracking-widest text-gray-500 uppercase mb-3">{member.role}</p>
//                                     <h3 className="text-2xl font-light text-white mb-4">{member.name}</h3>
//                                     <p className="text-gray-400 leading-relaxed">{member.bio}</p>
//                                 </div>
//                             </CardContent>
//                         </Card>
//                     ))}
//                 </div>
//             </div>
//         </section>
//     )
// }


export function TeamSection() {
    return (
        <section className="py-24 px-4 relative z-10">
            <div className="max-w-4xl mx-auto">
                <p className="text-sm tracking-widest text-gray-400 uppercase mb-4 text-center">Our Team</p>
                <h2 className="font-serif text-4xl md:text-6xl text-center mb-16 text-white text-balance">
                    Meet The Experts
                    <br />
                    Driving Innovation
                </h2>

                <div className="grid md:grid-cols-2 gap-x-0 gap-y-12">
                    {teamMembers.map((member, i) => (
                        <div key={i} className="text-center space-y-4">
                            <img
                                src={member.image}
                                alt={member.name}
                                className="w-48 h-48 mx-auto bg-gray-900 rounded-full mb-6"
                                style={{ objectPosition: '75% 50%' }}
                            />
                            <h3 className="text-xl font-semibold text-white">{member.name}</h3>
                            <p className="text-sm text-gray-400 uppercase tracking-wider">{member.role}</p>
                            <p className="text-gray-500 text-sm leading-relaxed">
                                {member.bio}
                            </p>
                        </div>
                    ))}
                </div>
            </div>
        </section>
    )
}