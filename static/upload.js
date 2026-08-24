
// Preview image before uploading
function previewFile(input) {
    const preview = document.getElementById('preview');
    const file = input.files[0];
    
    if (file) {
        // Check file size (client-side)
        if (file.size > 5 * 1024 * 1024) {
            alert('File too large! Max 5MB allowed.');
            input.value = '';
            return;
        }
        
        // Show preview
        const reader = new FileReader();
        reader.onload = function(e) {
            preview.src = e.target.result;
            preview.classList.add('show');
        };
        reader.readAsDataURL(file);
    } else {
        preview.classList.remove('show');
    }
}
