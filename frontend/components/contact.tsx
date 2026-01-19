"use client"

import type React from "react"
import { useState } from "react"
import { Button } from "./ui/button"
import { submitContactForm } from "../api/contact"

export function ContactForm() {
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    company: "",
    message: "",
  })


  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatus('loading');

    try {
      const result = await submitContactForm(formData);
      if (result.success) {
        setStatus('success');
        setFormData({ name: '', email: '', company: '', message: '' }); // Clear form
      } else {
        setStatus('error');
        setErrorMessage(result.message || 'Something went wrong. Please try again.');
      }
    } catch (error) {
      setStatus('error');
      setErrorMessage('Failed to connect to the server. Please check your internet connection.');
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setFormData((prev) => ({
      ...prev,
      [e.target.name]: e.target.value,
    }))
  }

  const [status, setStatus] = useState<'idle' | 'loading' | 'success' | 'error'>('idle');
  const [errorMessage, setErrorMessage] = useState('');



  return (
    <form onSubmit={handleSubmit} className="w-full max-w-2xl mx-auto space-y-8">
      <div className="space-y-6">
        {/* Name Field */}
        <div className="group">
          <label htmlFor="name" className="block text-sm tracking-wider text-gray-400 uppercase mb-3">
            Name
          </label>
          <input
            type="text"
            id="name"
            name="name"
            value={formData.name}
            onChange={handleChange}
            required
            className="w-full bg-transparent border-b border-gray-800 text-white px-0 py-3 focus:outline-none focus:border-white transition-colors duration-300 placeholder:text-gray-600"
            placeholder="Your name"
          />
        </div>

        {/* Email Field */}
        <div className="group">
          <label htmlFor="email" className="block text-sm tracking-wider text-gray-400 uppercase mb-3">
            Email
          </label>
          <input
            type="email"
            id="email"
            name="email"
            value={formData.email}
            onChange={handleChange}
            required
            className="w-full bg-transparent border-b border-gray-800 text-white px-0 py-3 focus:outline-none focus:border-white transition-colors duration-300 placeholder:text-gray-600"
            placeholder="your@email.com"
          />
        </div>

        {/* Company Field */}
        <div className="group">
          <label htmlFor="company" className="block text-sm tracking-wider text-gray-400 uppercase mb-3">
            Company
          </label>
          <input
            type="text"
            id="company"
            name="company"
            value={formData.company}
            onChange={handleChange}
            className="w-full bg-transparent border-b border-gray-800 text-white px-0 py-3 focus:outline-none focus:border-white transition-colors duration-300 placeholder:text-gray-600"
            placeholder="Your company"
          />
        </div>

        {/* Message Field */}
        <div className="group">
          <label htmlFor="message" className="block text-sm tracking-wider text-gray-400 uppercase mb-3">
            Message
          </label>
          <textarea
            id="message"
            name="message"
            value={formData.message}
            onChange={handleChange}
            required
            rows={2}
            className="w-full bg-transparent border-b border-gray-800 text-white px-0 py-0 focus:outline-none focus:border-white transition-colors duration-300 resize-none placeholder:text-gray-600"
            placeholder="Tell us about your project..."
          />
        </div>
      </div>

      {/* Submit Button */}
      <div className="pt-4 flex flex-col gap-4">
        <Button
          type="submit"
          disabled={status === 'loading'}
          className="bg-white text-black hover:bg-gray-200 px-8 py-6 text-sm tracking-wider uppercase transition-colors duration-300 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {status === 'loading' ? 'Sending...' : 'Send Message'}
        </Button>

        {/* Status Feedback Messages */}
        {status === 'success' && (
          <p className="text-green-500 text-sm tracking-wide">
            Message sent successfully! We'll be in touch soon.
          </p>
        )}

        {status === 'error' && (
          <p className="text-red-500 text-sm tracking-wide">
            {errorMessage}
          </p>
        )}
      </div>
    </form >
  )
}
