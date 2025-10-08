document.addEventListener('DOMContentLoaded', function() {
    // Initialize tool functionality
    initMergeTool();
    initSplitTool();
    initCompressTool();
    initWatermarkTool();
    initExtractTool();
    initConvertTool();
    
    // Handle conversion type switching
    const conversionRadios = document.querySelectorAll('input[name="type"]');
    const pdf2imgSection = document.getElementById('pdf2imgSection');
    const img2pdfSection = document.getElementById('img2pdfSection');
    
    if (conversionRadios.length > 0) {
        conversionRadios.forEach(radio => {
            radio.addEventListener('change', function() {
                if (this.value === 'pdf2img') {
                    pdf2imgSection.style.display = 'block';
                    img2pdfSection.style.display = 'none';
                } else {
                    pdf2imgSection.style.display = 'none';
                    img2pdfSection.style.display = 'block';
                }
            });
        });
    }
});

function initMergeTool() {
    const form = document.getElementById('mergeForm');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const files = document.getElementById('files').files;
        if (files.length < 2) {
            showError('Please select at least 2 PDF files');
            return;
        }
        
        processForm('/merge', new FormData(form), 'mergeBtn');
    });
}

function initSplitTool() {
    const form = document.getElementById('splitForm');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const file = document.getElementById('file').files[0];
        const pages = document.getElementById('pages').value;
        
        if (!file) {
            showError('Please select a PDF file');
            return;
        }
        
        if (!pages) {
            showError('Please specify pages to extract');
            return;
        }
        
        processForm('/split', new FormData(form), 'splitBtn');
    });
}

function initCompressTool() {
    const form = document.getElementById('compressForm');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const file = document.getElementById('file').files[0];
        if (!file) {
            showError('Please select a PDF file');
            return;
        }
        
        processForm('/compress', new FormData(form), 'compressBtn');
    });
}

function initWatermarkTool() {
    const form = document.getElementById('watermarkForm');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const file = document.getElementById('file').files[0];
        const text = document.getElementById('text').value;
        
        if (!file) {
            showError('Please select a PDF file');
            return;
        }
        
        if (!text) {
            showError('Please enter watermark text');
            return;
        }
        
        processForm('/watermark', new FormData(form), 'watermarkBtn');
    });
}

function initExtractTool() {
    const form = document.getElementById('extractForm');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const file = document.getElementById('file').files[0];
        if (!file) {
            showError('Please select a PDF file');
            return;
        }
        
        processForm('/extract', new FormData(form), 'extractBtn');
    });
}

function initConvertTool() {
    const form = document.getElementById('convertForm');
    if (!form) return;
    
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const conversionType = document.querySelector('input[name="type"]:checked').value;
        const formData = new FormData(form);
        
        if (conversionType === 'pdf2img') {
            const file = document.getElementById('pdfFile').files[0];
            if (!file) {
                showError('Please select a PDF file');
                return;
            }
        } else {
            const files = document.getElementById('imageFiles').files;
            if (files.length === 0) {
                showError('Please select at least one image file');
                return;
            }
        }
        
        processForm('/convert', formData, 'convertBtn');
    });
}

function processForm(url, formData, buttonId) {
    const button = document.getElementById(buttonId);
    const progress = document.getElementById('progress');
    const result = document.getElementById('result');
    const error = document.getElementById('error');
    
    // Reset states
    hideElement(result);
    hideElement(error);
    showElement(progress);
    disableButton(button);
    
    fetch(url, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        hideElement(progress);
        enableButton(button);
        
        if (data.success) {
            showSuccess(data);
        } else {
            showError(data.error || 'Something went wrong. Please try again.');
        }
    })
    .catch(error => {
        hideElement(progress);
        enableButton(button);
        showError('Network error. Please check your connection and try again.');
        console.error('Error:', error);
    });
}

function showSuccess(data) {
    const result = document.getElementById('result');
    const downloadLink = document.getElementById('downloadLink');
    const extractedText = document.getElementById('extractedText');
    const compressionInfo = document.getElementById('compressionInfo');
    
    // Set download link
    downloadLink.href = data.download_url;
    downloadLink.download = data.filename;
    
    // Handle specific tool results
    if (extractedText && data.text) {
        extractedText.value = data.text;
    }
    
    if (compressionInfo && data.original_size && data.compressed_size) {
        const originalMB = (data.original_size / (1024 * 1024)).toFixed(2);
        const compressedMB = (data.compressed_size / (1024 * 1024)).toFixed(2);
        const reduction = ((1 - data.compressed_size / data.original_size) * 100).toFixed(1);
        compressionInfo.innerHTML = `File size reduced from ${originalMB}MB to ${compressedMB}MB (${reduction}% reduction)`;
    }
    
    showElement(result);
    
    // Scroll to result
    result.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function showError(message) {
    const error = document.getElementById('error');
    error.textContent = message;
    showElement(error);
    
    // Scroll to error
    error.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function showElement(element) {
    if (element) {
        element.style.display = 'block';
    }
}

function hideElement(element) {
    if (element) {
        element.style.display = 'none';
    }
}

function disableButton(button) {
    if (button) {
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
    }
}

function enableButton(button) {
    if (button) {
        button.disabled = false;
        
        // Restore original button text based on button ID
        const buttonTexts = {
            'mergeBtn': '<i class="fas fa-object-group me-2"></i>Merge PDFs',
            'splitBtn': '<i class="fas fa-cut me-2"></i>Split PDF',
            'compressBtn': '<i class="fas fa-compress-alt me-2"></i>Compress PDF',
            'watermarkBtn': '<i class="fas fa-tint me-2"></i>Add Watermark',
            'extractBtn': '<i class="fas fa-font me-2"></i>Extract Text',
            'convertBtn': '<i class="fas fa-exchange-alt me-2"></i>Convert'
        };
        
        button.innerHTML = buttonTexts[button.id] || 'Submit';
    }
}

// File validation helper
function validateFile(file, allowedTypes, maxSizeMB) {
    const fileExtension = file.name.split('.').pop().toLowerCase();
    
    if (!allowedTypes.includes(fileExtension)) {
        return `File type not allowed. Allowed types: ${allowedTypes.join(', ')}`;
    }
    
    if (file.size > maxSizeMB * 1024 * 1024) {
        return `File size too large. Maximum size: ${maxSizeMB}MB`;
    }
    
    return null;
}