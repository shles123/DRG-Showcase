"use client"

import Link from "next/link"
import { useState, useRef, useEffect } from "react"
import { Menu, X, LogOut } from "lucide-react"
import { useSession, signOut } from "next-auth/react"
import {
    Dialog,
    DialogContent,
    DialogTitle,
    DialogTrigger,
} from "@/components/ui/dialog"
import { LoginForm } from "./login-form"

export function Navbar() {
    const [isOpen, setIsOpen] = useState(false)
    const [isDialogOpen, setIsDialogOpen] = useState(false)
    const [isProfileOpen, setIsProfileOpen] = useState(false)
    const profileRef = useRef<HTMLDivElement>(null)
    const { data: session, status } = useSession()

    // Public navigation links
    const publicNavLinks = [
        { label: "Mission", href: "#mission" },
        { label: "Our Team", href: "#our-team" },
        { label: "Contact", href: "#contact-form" },
    ]

    // Authenticated navigation links
    const authNavLinks = [
        { label: "Engine", href: "/engine" },
        { label: "Traces", href: "/traces" },
    ]

    const navLinks = status === "authenticated" ? authNavLinks : publicNavLinks

    // Close profile dropdown when clicking outside
    useEffect(() => {
        function handleClickOutside(event: MouseEvent) {
            if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
                setIsProfileOpen(false)
            }
        }
        document.addEventListener("mousedown", handleClickOutside)
        return () => document.removeEventListener("mousedown", handleClickOutside)
    }, [])

    const userImage = (() => {
        const email = session?.user?.email?.toLowerCase() || ""
        // Map emails to generic user avatars
        if (email.includes("user1")) return "/images/placeholder_1.jpg"
        if (email.includes("user2")) return "/images/placeholder_2.jpg"
        if (email.includes("user3")) return "/images/placeholder_3.jpg"
        if (email.includes("user4")) return "/images/placeholder_4.jpg"
        return "/images/default_avatar.jpg" // Fallback
    })()

    return (
        <nav className="sticky top-0 z-50 border-b border-gray-800 bg-blue backdrop-blur">
            <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
                <div className="flex h-16 items-center justify-between">
                    <div className="flex shrink-0 items-center">
                        <Link href="/" className="flex items-center font-bold text-xl text-white group">
                            <img
                                src="/logo_blue.svg"
                                alt="DRG Logo"
                                className="h-9 w-9"
                            />
                            <span className="tracking-wider">DRG</span>
                        </Link>
                    </div>

                    {/* Desktop Navigation */}
                    <div className="hidden items-center gap-1 md:flex">
                        {navLinks.map((link) => (
                            <Link
                                key={link.label}
                                href={link.href}
                                className="px-3 py-1.5 text-sm font-medium text-gray-300 transition-colors hover:text-white hover:bg-gray-800 rounded-md"
                            >
                                {link.label}
                            </Link>
                        ))}
                    </div>

                    {/* Auth Section */}
                    <div className="flex items-center gap-3">
                        {status === "authenticated" ? (
                            /* Profile Avatar with Dropdown */
                            <div className="relative" ref={profileRef}>
                                <button
                                    onClick={() => setIsProfileOpen(!isProfileOpen)}
                                    className="flex h-9 w-9 items-center justify-center rounded-full overflow-hidden border-2 border-gray-700 hover:border-gray-500 transition-colors focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2 focus:ring-offset-black"
                                >
                                    <img
                                        src={userImage}
                                        alt="Profile"
                                        className="h-full w-full object-cover"
                                    />
                                </button>

                                {/* Dropdown Menu */}
                                {isProfileOpen && (
                                    <div className="absolute left-0 mt-2 w-48 origin-top-right rounded-md bg-gray-900 border border-gray-800 shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
                                        <div className="py-1">
                                            <button
                                                onClick={() => {
                                                    setIsProfileOpen(false)
                                                    signOut()
                                                }}
                                                className="flex w-full items-center gap-2 px-4 py-2 text-sm text-gray-300 hover:bg-gray-800 hover:text-white transition-colors rounded-md"
                                            >
                                                <LogOut className="h-4 w-4" />
                                                Logout
                                            </button>
                                        </div>
                                    </div>
                                )}
                            </div>
                        ) : (
                            <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
                                <DialogTrigger asChild>
                                    <button className="hidden text-sm text-gray-300 transition-colors hover:text-white hover:bg-gray-800 rounded-md px-3 py-1.5 sm:inline cursor-pointer">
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
                                    <DialogTitle className="sr-only">Admin Login</DialogTitle>
                                    <LoginForm onSuccess={() => setIsDialogOpen(false)} />
                                </DialogContent>
                            </Dialog>
                        )}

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

            {/* Mobile Menu Overlay */}
            {isOpen && (
                <div className="absolute top-full left-0 right-0 border-b border-gray-800 bg-blue/98 backdrop-blur-xl md:hidden shadow-2xl animate-in slide-in-from-top-2 duration-300">
                    <div className="flex flex-col items-center py-12 px-6 space-y-8">
                        {navLinks.map((link) => (
                            <Link
                                key={link.label}
                                href={link.href}
                                className="text-2xl font-medium text-gray-300 transition-all hover:text-white hover:scale-105 active:scale-95"
                                onClick={() => setIsOpen(false)}
                            >
                                {link.label}
                            </Link>
                        ))}

                        <div className="w-16 h-px bg-gray-800/50 my-2" />

                        {status === "authenticated" ? (
                            <button
                                onClick={() => {
                                    setIsOpen(false)
                                    signOut()
                                }}
                                className="flex items-center gap-3 text-2xl font-medium text-gray-300 hover:text-white transition-all active:scale-95"
                            >
                                <LogOut className="h-6 w-6" />
                                Logout
                            </button>
                        ) : (
                            <button
                                onClick={() => {
                                    setIsOpen(false)
                                    setIsDialogOpen(true)
                                }}
                                className="text-2xl font-medium text-gray-300 hover:text-white transition-all active:scale-95"
                            >
                                Admin Portal
                            </button>
                        )}
                    </div>
                </div>
            )}
        </nav>
    )
}
