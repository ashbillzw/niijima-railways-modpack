// Simple Planes 5.3.3 removed the book content but kept its recipe.
ServerEvents.recipes(event => {
    event.remove({ id: 'simpleplanes:plane_book' });
});
