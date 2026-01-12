import { Request, Response } from 'express';
import * as contactService from './contact.service';
import { ContactRequest } from './contact.types';

export const handleContactForm = async (req: Request, res: Response) => {
    try {
        const { name, email, company, message }: ContactRequest = req.body;

        // Basic validation for required fields
        if (!name || !email || !message) {
            return res.status(400).json({
                success: false,
                message: 'Name, Email, and Message are required.'
            });
        }

        await contactService.sendContactEmail({ name, email, company, message });

        return res.status(200).json({
            success: true,
            message: 'Inquiry received! We will get back to you soon.'
        });

    } catch (error) {
        return res.status(500).json({
            success: false,
            message: 'Internal server error.'
        });
    }
};