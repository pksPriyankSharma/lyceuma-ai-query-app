import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import * as z from 'zod';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Progress } from '@/components/ui/progress';
import { Loader2, Send, User, LogOut, Brain, Shield } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

const querySchema = z.object({
  query: z.string().min(1, 'Please enter a query').max(2000, 'Query must be less than 2000 characters'),
  attachments: z.any()
    .refine((files) => !files || files.length === 0 || files.length <= 5, 'You can upload a maximum of 5 files.')
    .refine((files) => !files || files.length === 0 || Array.from(files).every(file => file.size <= 50 * 1024 * 1024), 'Each file must be 50MB or less.')
    .optional()
});

export const QueryInterface = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [attachedFiles, setAttachedFiles] = useState([]);
  const [error, setError] = useState('');
  const [response, setResponse] = useState(null);
  const [progress, setProgress] = useState(0);
  const { user, logout, submitQuery } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset
  } = useForm({
    resolver: zodResolver(querySchema)
  });

  const onSubmit = async (data) => {
    setIsLoading(true);
    setError('');
    setResponse(null);
    setProgress(0);

    try {
      // Simulate progress for better UX
      const progressInterval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      const result = await submitQuery(data.query, data.attachments);
      
      clearInterval(progressInterval);
      setProgress(100);
      
      setTimeout(() => {
        setResponse(result);
        reset();
        setAttachedFiles([]);
        setProgress(0);
      }, 300);
      
    } catch (err) {
      setProgress(0);
      console.error('Query submission error:', err);
      
      let errorMessage = 'Failed to submit query. Please try again.';
      
      if (err.detail) {
        errorMessage = err.detail;
      } else if (err.message) {
        errorMessage = err.message;
      } else if (typeof err === 'string') {
        errorMessage = err;
      }
      
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center space-x-3">
        <div className="bg-gradient-to-br from-purple-500 to-pink-500 p-2 rounded-lg shadow-md">
          <Brain className="h-6 w-6 text-white" />
        </div>
        <div>
          <h2 className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent">Submit Your Query</h2>
          <p className="text-gray-600">Get instant answers with our AI learning assistant</p>
        </div>
      </div>

      {/* Query Input */}
      <Card>
          <CardHeader>
            <CardTitle>Submit Your Query</CardTitle>
            <CardDescription>
              Ask any question or provide text for AI analysis. Our system will process your input and provide intelligent responses.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            {isLoading && (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm text-gray-600">
                  <span>Processing your query...</span>
                  <span>{progress}%</span>
                </div>
                <Progress value={progress} className="w-full" />
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="query">Your Query</Label>
                <Textarea
                  id="query"
                  placeholder="Enter your question, mathematical functions, chemical equations, or competitive exam questions here..."
                  className="min-h-[150px] resize-none"
                  {...register('query')}
                />
                {errors.query && (
                  <p className="text-sm text-red-600">{errors.query.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="attachments">Attach Files (Max 5 files, 50MB each)</Label>
                <Input
                  id="attachments"
                  type="file"
                  multiple
                  {...register('attachments')}
                  onChange={(e) => setAttachedFiles(Array.from(e.target.files))}
                />
                {errors.attachments && (
                  <p className="text-sm text-red-600">{errors.attachments.message}</p>
                )}
                {attachedFiles.length > 0 && (
                  <div className="text-sm text-gray-600">
                    Attached: {attachedFiles.map(file => file.name).join(', ')}
                  </div>
                )}
              </div>

              <Button type="submit" className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white shadow-md" disabled={isLoading}>
                {isLoading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    <Send className="mr-2 h-4 w-4" />
                    Submit Query
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

      {/* Response Display */}
      {response && (
        <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Brain className="h-5 w-5 text-purple-600" />
                <span>Search Results</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="bg-gray-50 rounded-lg p-4">
                <p className="text-sm text-gray-600 mb-2">
                  <strong>Status:</strong> {response.message}
                </p>
                <p className="text-sm text-gray-600 mb-4">
                  <strong>Found {response.results?.length || 0} relevant matches</strong>
                </p>
              </div>
              
              {response.results && response.results.length > 0 ? (
                <div className="space-y-4">
                  {response.results.map((result, index) => (
                    <div key={index} className="border rounded-lg p-4 bg-white">
                      <div className="flex justify-between items-start mb-2">
                        <h4 className="font-semibold text-gray-900">Match {index + 1}</h4>
                        <span className="text-sm bg-gradient-to-r from-purple-100 to-pink-100 text-purple-800 px-2 py-1 rounded">
                          {(result.similarity_score * 100).toFixed(1)}% match
                        </span>
                      </div>
                      <p className="text-gray-700 mb-2">{result.text}</p>
                      <div className="text-xs text-gray-500 space-y-1">
                        <p><strong>Source:</strong> {result.file_name}</p>
                        <p><strong>Chunk:</strong> {result.chunk_index + 1} of {result.total_chunks}</p>
                        <p><strong>Processed:</strong> {new Date(result.timestamp).toLocaleString()}</p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <Brain className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                  <p>No relevant matches found for your query.</p>
                  <p className="text-sm mt-2">Try rephrasing your question or uploading more documents.</p>
                </div>
              )}
            </CardContent>
          </Card>
        )}

      {/* Features Info */}
      <Card className="bg-blue-50 border-blue-200">
        <CardContent className="pt-6">
          <div className="grid md:grid-cols-3 gap-4 text-center">
            <div>
              <div className="bg-blue-100 w-12 h-12 rounded-lg flex items-center justify-center mx-auto mb-2">
                <Brain className="h-6 w-6 text-blue-600" />
              </div>
              <h3 className="font-semibold text-gray-900">AI-Powered</h3>
              <p className="text-sm text-gray-600">Advanced language models for intelligent responses</p>
            </div>
            <div>
              <div className="bg-green-100 w-12 h-12 rounded-lg flex items-center justify-center mx-auto mb-2">
                <Shield className="h-6 w-6 text-green-600" />
              </div>
              <h3 className="font-semibold text-gray-900">Secure</h3>
              <p className="text-sm text-gray-600">Email verification and secure authentication</p>
            </div>
            <div>
              <div className="bg-purple-100 w-12 h-12 rounded-lg flex items-center justify-center mx-auto mb-2">
                <Send className="h-6 w-6 text-purple-600" />
              </div>
              <h3 className="font-semibold text-gray-900">Fast</h3>
              <p className="text-sm text-gray-600">Quick processing and real-time responses</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
