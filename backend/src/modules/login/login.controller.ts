import { Request, Response } from 'express';
import { loginSchema } from './login.schema';
import { loginService } from './login.service';
import { z } from 'zod';

export const handleLogin = async (req: Request, res: Response) => {
    try {
        // 1. Validate Input
        const data = loginSchema.parse(req.body);

        // 2. Call Service
        const result = await loginService.login(data);

        // 3. Return Response
        res.json(result);
    } catch (error) {
        if (error instanceof z.ZodError) {
            res.status(400).json({ error: 'Validation Error', details: error.issues });
        } else if (error instanceof Error && error.message === 'Invalid credentials') {
            res.status(401).json({ error: 'Invalid credentials' });
        } else {
            console.error('Login error:', error);
            res.status(500).json({ error: 'Internal Server Error' });
        }
    }
};
