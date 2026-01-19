"use client"

import Image from "next/image"
import { Card, CardContent } from "./ui/card"

const teamMembers = [
    {
        name: "Jack Kessel",
        role: "Director of Operations",
        image: "/images/jack_kessel.jpg",
    },
    {
        name: "Goni Rosenman",
        role: "Technical Director",
        image: "/images/goni_rosenman.jpg",
    },
    {
        name: "Noah Schlesinger",
        role: "Lead Engineer",
        image: "/images/noah_schlesinger.jpg",
    },
    {
        name: "Rami Alsaman",
        role: "Principle of Consciousness",
        image: "/images/rami_alsaman.jpg",
    },
]


export function TeamSection({ id }: { id?: string }) {
    return (
        <section id={id} className="py-24 px-4 relative z-10">
            <div className="max-w-4xl mx-auto">
                <p className="text-sm tracking-widest text-gray-400 uppercase mb-4 text-center">Our Team</p>
                <h2 className="font-serif text-4xl md:text-5xl text-center mb-16 text-white text-balance">
                    Meet The Experts
                    <br />
                    Driving Innovation
                </h2>

                <div className="grid grid-cols-1 gap-y-20 md:grid-cols-2 md:gap-x-0 md:gap-y-20 lg:grid-cols-4 lg:gap-x-80 lg:gap-y-10">
                    {teamMembers.map((member, i) => (
                        // <div key={i} className="w-48 aspect-4/5 mb-6 overflow-hidden rounded-2xl bg-gray-900">
                        //     <img
                        //         src={member.image}
                        //         alt={member.name}
                        //         className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
                        //     // className="w-48 h-48 mx-auto bg-gray-900 rounded-full mb-4"
                        //     // style={{ objectPosition: '75% 50%' }}
                        //     />
                        <div key={i} className="flex flex-col items-center">
                            <div className="w-48 aspect-4/5 mb-4 overflow-hidden rounded-xl bg-gray-900 shadow-2xl">
                                <img
                                    src={member.image}
                                    alt={member.name}
                                    className="w-full h-full object-cover"
                                />
                            </div>
                            <div className="w-48 text-left space-y-2">
                                <h3 className="text-xl font-semibold text-white">{member.name}</h3>
                                <p className="text-sm text-gray-400 uppercase tracking-wider">{member.role}</p>
                                {/* <p className="text-gray-500 text-sm leading-relaxed">
                                    {member.bio}
                                </p> */}
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </section >
    )
}