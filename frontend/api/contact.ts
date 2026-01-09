export const submitContactForm = async (formData: {
    name: string;
    email: string;
    company?: string;
    message: string;
}) => {
    const response = await fetch('http://localhost:5001/api/contact', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
    });

    return response.json();
};