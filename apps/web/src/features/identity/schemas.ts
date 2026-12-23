import { z } from "zod";

export const loginSchema = z.object({
  email: z.email("Enter a valid email."),
  password: z.string().min(1, "Enter your password."),
});

export const registerSchema = z.object({
  display_name: z.string().trim().min(1, "Tell us your name.").max(80),
  email: z.email("Enter a valid email."),
  password: z.string().min(8, "Use at least 8 characters.").max(128),
});

export type LoginValues = z.infer<typeof loginSchema>;
export type RegisterValues = z.infer<typeof registerSchema>;

export const accountSchema = z.object({
  display_name: z.string().trim().min(1, "Tell us your name.").max(80),
  timezone: z.string().min(1, "Choose your time zone."),
  explanation_language: z.enum(["en", "es"]),
});

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password."),
    new_password: z.string().min(8, "Use at least 8 characters.").max(128),
    confirm_password: z.string(),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    path: ["confirm_password"],
    message: "The passwords don't match.",
  });

export const deleteAccountSchema = z.object({
  password: z.string().min(1, "Enter your password."),
});

export type AccountValues = z.infer<typeof accountSchema>;
export type DeleteAccountValues = z.infer<typeof deleteAccountSchema>;
export type ChangePasswordValues = z.infer<typeof changePasswordSchema>;
