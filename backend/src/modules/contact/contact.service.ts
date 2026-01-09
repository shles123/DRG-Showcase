import nodemailer from 'nodemailer';
import { ContactRequest } from './contact.types';

export const sendContactEmail = async (data: ContactRequest): Promise<void> => {
    const { name, email, company, message } = data;

    const transporter = nodemailer.createTransport({
        service: 'gmail',
        auth: {
            user: process.env.EMAIL_USER,
            pass: process.env.EMAIL_PASS,
        },
    });

    const mailOptions = {
        from: email,
        to: process.env.EMAIL_USER,
        subject: `New Inquiry from ${name} ${company ? `(${company})` : ''}`,
        text: `
      New message from your website contact form:

      Name: ${name}
      Email: ${email}
      Company: ${company || 'Not provided'}

      Message:
      ${message}
    `,
    };

    try {
        await transporter.sendMail(mailOptions);
    } catch (error) {
        console.error('Email Service Error:', error);
        throw new Error('Could not send email');
    }
};