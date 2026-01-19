import { z } from 'zod';

export const loginSchema = z.object({
    email: z.email({ message: "Invalid email address" }),
    password: z.string().min(4, { message: "Invalid email or password" }),
});

export type LoginInput = z.infer<typeof loginSchema>;
