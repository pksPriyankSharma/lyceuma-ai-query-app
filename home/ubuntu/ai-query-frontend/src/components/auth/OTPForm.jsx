import React, { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Shield, ArrowLeft } from 'lucide-react';
import { useAuth } from '../../contexts/AuthContext';

const otpSchema = z.object({
  otpCode: z.string().length(6, 'OTP must be exactly 6 digits').regex(/^\d+$/, 'OTP must contain only numbers')
});

export const OTPForm = ({ email, onSuccess, onBack, otpForTesting }) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const { verifyOTP } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    setValue
  } = useForm({
    resolver: zodResolver(otpSchema)
  });

  // Auto-fill OTP for testing purposes
  useEffect(() => {
    if (otpForTesting) {
      setValue('otpCode', otpForTesting);
    }
  }, [otpForTesting, setValue]);

  const onSubmit = async (data) => {
    setIsLoading(true);
    setError('');
    setSuccess('');

    try {
      await verifyOTP(email, data.otpCode);
      setSuccess('Email verified successfully! You can now sign in.');
      
      // Wait a moment to show success message, then call onSuccess
      setTimeout(() => {
        if (onSuccess) {
          onSuccess();
        }
      }, 1500);
    } catch (err) {
      setError(err.detail || 'Invalid or expired OTP. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Card className="w-full max-w-md mx-auto">
      <CardHeader className="space-y-1">
        <div className="flex items-center space-x-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={onBack}
            className="p-1"
          >
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <div>
            <CardTitle className="text-2xl font-bold">Verify Email</CardTitle>
          </div>
        </div>
        <CardDescription>
          Enter the 6-digit code sent to <strong>{email}</strong>
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {error && (
          <Alert variant="destructive">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        
        {success && (
          <Alert className="border-green-200 bg-green-50 text-green-800">
            <AlertDescription>{success}</AlertDescription>
          </Alert>
        )}

        {otpForTesting && (
          <Alert className="border-blue-200 bg-blue-50 text-blue-800">
            <AlertDescription>
              <strong>Development Mode:</strong> OTP code has been auto-filled for testing: {otpForTesting}
            </AlertDescription>
          </Alert>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="otpCode">Verification Code</Label>
            <div className="relative">
              <Shield className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <Input
                id="otpCode"
                type="text"
                placeholder="Enter 6-digit code"
                className="pl-10 text-center text-lg tracking-widest"
                maxLength={6}
                {...register('otpCode')}
              />
            </div>
            {errors.otpCode && (
              <p className="text-sm text-red-600">{errors.otpCode.message}</p>
            )}
          </div>

          <Button type="submit" className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white shadow-md" disabled={isLoading}>
            {isLoading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Verifying...
              </>
            ) : (
              'Verify Email'
            )}
          </Button>
        </form>

        <div className="text-center">
          <p className="text-sm text-muted-foreground">
            Didn't receive the code?{' '}
            <button
              type="button"
              className="text-primary hover:underline font-medium"
              onClick={() => {
                // TODO: Implement resend OTP functionality
                alert('Resend OTP functionality will be implemented in future updates.');
              }}
            >
              Resend
            </button>
          </p>
        </div>
      </CardContent>
    </Card>
  );
};
