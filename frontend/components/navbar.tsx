"use client"

import Link from "next/link"
import { useState } from "react"
import { Menu, X } from "lucide-react"
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "@/components/ui/dialog"
import { LoginForm } from "./login-form"

export function Navbar() {
    const [isOpen, setIsOpen] = useState(false)

    const navLinks = [
        { label: "Mission", href: "#mission" },
        { label: "Our Team", href: "#our-team" },
        { label: "Contact", href: "#contact-form" },
    ]

    return (
        <nav className="sticky top-0 z-50 border-b border-gray-800 bg-black/95 backdrop-blur">
            <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
                <div className="flex h-16 items-center justify-between">
                    {/* Logo */}
                    <div className="flex shrink-0 items-center">
                        <Link href="#home" className="flex items-center gap-1 font-bold text-xl text-white">
                            <div className="flex h-5 w-5 items-center justify-center rounded bg-white">
                                <span className="text-[1.9rem] font-purple text-black translate-y-[4.5px]">*</span>
                            </div>
                            <span>DRG</span>
                        </Link>
                    </div>

                    {/* Desktop Navigation */}
                    <div className="hidden items-center gap-1 md:flex">
                        {navLinks.map((link) => (
                            <Link
                                key={link.label}
                                href={link.href}
                                className="px-3 py-2 text-sm font-medium text-gray-300 transition-colors hover:text-white"
                            >
                                {link.label}
                            </Link>
                        ))}
                    </div>

                    {/* Auth Buttons */}
                    <div className="flex items-center gap-3">
                        <Dialog>
                            <DialogTrigger asChild>
                                {/* Your existing Link from the screenshot */}
                                <button className="hidden text-sm text-gray-300 transition-colors hover:text-white sm:inline">
                                    Admin Portal
                                </button>
                            </DialogTrigger>
                            <DialogContent
                                className="
                                    sm:max-w-[425px] 
                                    bg-black 
                                    border-gray-800
                                    duration-300
                                    animate-in
                                    fade-in-0
                                    zoom-in-95
                                    data-[state=closed]:slide-out-to-right-1/2 
                                    data-[state=closed]:slide-out-to-top-[48%]
                                    data-[state=open]:slide-in-from-right-1/2
                                    data-[state=open]:slide-in-from-top-[48%]
                                    sm:zoom-in-95"
                            >
                                <LoginForm />
                            </DialogContent>
                        </Dialog>

                        {/* Mobile Menu Button */}
                        <button
                            onClick={() => setIsOpen(!isOpen)}
                            className="inline-flex items-center justify-center rounded-md p-2 text-gray-400 hover:bg-gray-800 hover:text-white md:hidden"
                            aria-expanded="false"
                        >
                            <span className="sr-only">Open main menu</span>
                            {isOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
                        </button>
                    </div>
                </div>
            </div>

            {/* Mobile Menu */}
            {
                isOpen && (
                    <div className="border-t border-gray-800 md:hidden">
                        <div className="space-y-1 px-2 pb-3 pt-2">
                            {navLinks.map((link) => (
                                <Link
                                    key={link.label}
                                    href={link.href}
                                    className="block rounded-md px-3 py-2 text-base font-medium text-gray-300 transition-colors hover:bg-gray-800 hover:text-white"
                                    onClick={() => setIsOpen(false)}
                                >
                                    {link.label}
                                </Link>
                            ))}
                            <Link
                                href="/login"
                                className="block rounded-md px-3 py-2 text-base font-medium text-gray-300 transition-colors hover:bg-gray-800 hover:text-white"
                                onClick={() => setIsOpen(false)}
                            >
                                Admin Portal
                            </Link>
                        </div>
                    </div>
                )
            }
        </nav >
    )
}
